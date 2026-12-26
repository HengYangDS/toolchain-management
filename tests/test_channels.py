"""Each package manager's reconcile reader, with a fake runner."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from support import receipt, runner

from toolchain_management.channels import (
    go,
    homebrew,
    mas,
    mise,
    moves_back,
    npm,
    pnpm,
    uv,
)


class MovesBack(unittest.TestCase):
    def test_only_an_older_release_number_is_a_step_back(self):
        for installed, target, back in (
            ("0.10.63", "0.10.60", True),
            ("0.10.9", "0.10.10", False),
            ("v0.0.4", "v0.0.3", True),
            ("24.1a1", "23.12.1", True),
            ("1.0.post1", "1.0", True),
            ("1.0rc1", "1.0", False),
            ("1.0", "1", False),
            ("nightly", "1.0", False),
            ("2024.1", "1!1.0", False),
        ):
            with self.subTest(installed=installed, target=target):
                self.assertEqual(moves_back(installed, target), back)


class Homebrew(unittest.TestCase):
    def test_taps_missing_and_undeclared(self):
        r = homebrew.reconcile_taps(
            ({"name": "a/b"}, {"name": "e/f"}), runner({("brew", "tap"): (0, "a/b\nc/d\n", "")})
        )
        self.assertEqual(
            (r["missing"], r["undeclared"], r["declared"], r["installed"]), (["e/f"], ["c/d"], 2, 2)
        )

    def test_formulae_use_installed_on_request_including_non_leaves(self):
        records = [
            ("act", "act", True),
            ("deno", "deno", True),
            ("memo", "antoniorodr/memo/memo", True),
            ("rust", "rust", True),
            ("openjdk@25", "openjdk@25", True),
            ("openssl@3", "openssl@3", False),
        ]
        info = {
            "formulae": [
                {"name": n, "full_name": f, "installed": [{"installed_on_request": q}]}
                for n, f, q in records
            ]
        }
        entries = ({"name": "act"}, {"name": "deno"}, {"name": "antoniorodr/memo/memo"})
        run = runner({("brew", "info", "--json=v2", "--installed"): (0, json.dumps(info), "")})
        r = homebrew.reconcile_formulae(entries, run)
        self.assertEqual((r["missing"], r["undeclared"]), ([], ["openjdk@25", "rust"]))
        self.assertEqual((r["declared"], r["installed"], r["requested"]), (3, 6, 5))

    def test_casks_compare_short_names(self):
        run = runner({("brew", "list", "--cask"): (0, "aigw\nopen-design\n", "")})
        r = homebrew.reconcile_casks(({"name": "hengyangds/tap/aigw"},), run)
        self.assertEqual((r["missing"], r["undeclared"]), ([], ["open-design"]))

    def test_a_failing_command_raises_with_its_message(self):
        with self.assertRaisesRegex(RuntimeError, "no taps"):
            homebrew.reconcile_taps((), runner({("brew", "tap"): (1, "", "no taps")}))


class Others(unittest.TestCase):
    def test_mas_compares_ids(self):
        out = "6760705915  文心          (3.3.7)\n1354318707  Core Tunnel   (5.2.2)\n"
        entries = ({"name": "文心", "id": 6760705915}, {"name": "Xcode", "id": 497799835})
        r = mas.reconcile(entries, runner({("mas", "list"): (0, out, "")}))
        self.assertEqual(
            (r["missing"], r["undeclared"]), (["Xcode (497799835)"], ["Core Tunnel (1354318707)"])
        )

    def test_go_reads_gobin_then_the_first_gopath(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as second:
            for name in ("blogwatcher", "other"):
                Path(folder, name).touch()
            entries = (
                {"name": "github.com/Hyaxia/blogwatcher/cmd/blogwatcher"},
                {"name": "example.com/x/cmd/missing"},
            )
            r = go.reconcile(entries, runner({("go", "env"): (0, folder + "\n/tmp/gopath\n", "")}))
            self.assertEqual((r["missing"], r["undeclared"]), (["missing"], ["other"]))
            Path(second, "bin").mkdir()
            Path(second, "bin", "tool").touch()
            r = go.reconcile(
                ({"name": "example.com/tool"},),
                runner({("go", "env"): (0, "\n" + second + os.pathsep + "/x\n", "")}),
            )
            self.assertEqual((r["missing"], r["undeclared"]), ([], []))

    def test_pnpm_reads_dependencies(self):
        data = [
            {
                "path": "/x",
                "dependencies": {"paperclipai": {"version": "1"}, "other": {"version": "1"}},
            }
        ]
        r = pnpm.reconcile(
            ({"name": "paperclipai"},), runner({("pnpm", "ls"): (0, json.dumps(data), "")})
        )
        self.assertEqual((r["missing"], r["undeclared"]), ([], ["other"]))

    def test_mise_compares_versions_and_requests(self):
        data = {
            "github:HengYangDS/architecture-publisher": [
                {"version": "0.29.0", "requested_version": "latest"}
            ],
            "npm": [{"version": "12.2.4", "requested_version": "12.2.4", "installed": True}],
            "tool": [{"version": "1.0", "requested_version": "latest", "installed": True}],
            "late": [{"version": "1.0", "requested_version": "1.0", "installed": True}],
            "pinned": [{"version": "2.0", "requested_version": "2.0", "installed": True}],
            "moving": [{"version": "3.0", "requested_version": "3", "installed": True}],
            "absent": [{"version": "1.0", "requested_version": "1.0", "installed": False}],
        }
        entries = (
            {"name": "github:HengYangDS/architecture-publisher", "version": "latest"},
            {"name": "npm", "version": "12.2.3"},
            {"name": "tool", "version": "1.0"},
            {"name": "pinned", "version": "2.0"},
            {"name": "moving", "version": "latest"},
            {"name": "gone", "version": "1"},
        )
        calls = []
        r = mise.reconcile(
            entries,
            runner(
                {
                    ("mise", "-C", "/", "ls", "--global", "--json"): (
                        0,
                        json.dumps(data),
                        "",
                    )
                },
                calls,
            ),
        )
        self.assertEqual(calls, [["mise", "-C", "/", "ls", "--global", "--json"]])
        self.assertEqual((r["missing"], r["undeclared"]), (["gone"], ["late"]))
        self.assertEqual(
            r["mismatch"],
            [
                {"name": "npm", "declared": "12.2.3", "installed": "12.2.4"},
                {"name": "tool", "declared": "1.0", "installed": "requested latest"},
                {"name": "moving", "declared": "latest", "installed": "requested 3"},
            ],
        )


class Npm(unittest.TestCase):
    def test_the_executable_follows_the_mise_declaration(self):
        run = runner({("mise", "which", "npm"): (0, "/x/npm\n", "")})
        self.assertEqual(npm.executable(({"name": "npm", "version": "1"},), run), "/x/npm")
        self.assertEqual(npm.executable(({"name": "node", "version": "1"},), run), "npm")

    def test_npm_itself_is_the_runtime_and_not_compared(self):
        deps = {"dependencies": {"mcporter": {}, "npm": {}, "extra": {}, "gone": {"missing": True}}}
        r = npm.reconcile(
            ({"name": "mcporter"}, {"name": "gone"}),
            "/x/npm",
            runner({("/x/npm", "ls"): (1, json.dumps(deps), "")}),
        )
        self.assertEqual((r["missing"], r["undeclared"], r["installed"]), (["gone"], ["extra"], 2))

    def test_exit_one_without_a_package_list_fails(self):
        with self.assertRaisesRegex(RuntimeError, "network"):
            npm.reconcile((), "/x/npm", runner({("/x/npm", "ls"): (1, "", "npm error network")}))
        with self.assertRaisesRegex(RuntimeError, "no JSON object"):
            npm.reconcile((), "/x/npm", runner({("/x/npm", "ls"): (0, "[]", "")}))


class Uv(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.tools = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def run_uv(self, listing):
        return runner(
            {
                ("uv", "tool", "list"): (0, listing, ""),
                ("uv", "tool", "dir"): (0, f"{self.tools}\n", ""),
            }
        )

    def test_main_requirement_extras_pin_source_and_with(self):
        receipt(
            self.tools,
            "agent-reach",
            [
                {"name": "agent-reach", "path": "/w/a.whl"},
                {"name": "feedparser", "path": "/w/b.whl"},
            ],
        )
        receipt(self.tools, "glmocr", [{"name": "glmocr", "extras": ["layout"]}])
        receipt(
            self.tools,
            "drift",
            [{"name": "drift", "extras": ["mcp"]}, {"name": "dep", "specifier": "==1.0"}],
        )
        receipt(self.tools, "wheel-tool", [{"name": "wheel-tool", "path": "/old/a.whl"}])
        receipt(self.tools, "foo_bar", [{"name": "foo_bar"}])
        listing = (
            "agent-reach v1.6.1 [required: file:///w/a.whl]\n- agent-reach\n"
            "glmocr v0.1.5\n- glmocr\ndrift v2.0.0\n- drift\n"
            "wheel-tool v1.0\nfoo_bar v1.0\nextra-tool v1.0\nno-receipt v1\n\n"
        )
        entries = (
            {"name": "agent-reach", "path": "/w/a.whl", "with": ["feedparser @ file:///w/b.whl"]},
            {"name": "glmocr", "extras": ["layout"]},
            {"name": "drift", "extras": ["serve"], "spec": "==2.0", "with": ["dep==2.0"]},
            {"name": "wheel-tool", "path": "/new/a.whl"},
            {"name": "foo-bar"},
            {"name": "no-receipt"},
            {"name": "absent"},
        )
        r = uv.reconcile(entries, self.tools, self.run_uv(listing))
        self.assertEqual((r["missing"], r["undeclared"]), (["absent"], ["extra-tool"]))
        self.assertEqual(
            r["mismatch"],
            [
                {
                    "name": "drift",
                    "declared": 'requirement drift[serve]==2.0; with ["dep==2.0"]',
                    "installed": 'requirement drift[mcp]; with ["dep==1.0"]',
                },
                {
                    "name": "wheel-tool",
                    "declared": "requirement wheel-tool @ file:///new/a.whl",
                    "installed": "requirement wheel-tool @ file:///old/a.whl",
                },
                {"name": "no-receipt", "declared": "receipt", "installed": "no uv-receipt.toml"},
            ],
        )

    def test_catalog_relative_and_home_references(self):
        catalog = self.tools / "catalog"
        receipt(
            self.tools,
            "reach",
            [
                {"name": "reach", "path": str(catalog / "vendor/a.whl")},
                {"name": "d", "path": str(catalog / "vendor/b.whl")},
            ],
        )
        with tempfile.TemporaryDirectory() as home, mock.patch.dict("os.environ", {"HOME": home}):
            receipt(
                self.tools,
                "symphron",
                [{"name": "symphron", "directory": f"{home}/projects/symphron"}],
            )
            entries = (
                {"name": "reach", "path": "vendor/a.whl", "with": ["d @ file://vendor/b.whl"]},
                {"name": "symphron", "path": "~/projects/symphron"},
            )
            r = uv.reconcile(entries, catalog, self.run_uv("reach v1\nsymphron v1\n"))
        self.assertEqual((r["mismatch"], r["missing"]), ([], []))

    def test_a_pin_only_difference(self):
        receipt(self.tools, "inspect-ai", [{"name": "inspect-ai", "specifier": "==0.3.297"}])
        r = uv.reconcile(
            ({"name": "inspect-ai", "spec": "==0.3.298"},),
            self.tools,
            self.run_uv("inspect-ai v0.3.297\n"),
        )
        self.assertEqual(r["mismatch"][0]["declared"], "requirement inspect-ai==0.3.298")


class Pnpm(unittest.TestCase):
    def test_listing_installed_bin_dir_and_paths(self):
        data = [
            {
                "path": "/Users/x/Library/pnpm/global/v11",
                "dependencies": {
                    "paperclipai": {
                        "version": "2026.1214.0",
                        "path": "/g/1374/node_modules/paperclipai",
                    }
                },
            }
        ]
        run = runner(
            {
                ("pnpm", "ls"): (0, json.dumps(data), ""),
                ("pnpm", "bin", "-g"): (0, "/Users/x/Library/pnpm\n", ""),
            }
        )
        self.assertEqual(pnpm.installed(run), {"paperclipai": "2026.1214.0"})
        self.assertEqual(pnpm.bin_dir(run), "/Users/x/Library/pnpm")
        self.assertEqual(
            pnpm.tool_paths(
                "/Users/x/Library/pnpm", "/g/1374/node_modules/paperclipai", "paperclipai"
            ),
            ["/g/1374/node_modules/paperclipai", "/Users/x/Library/pnpm/paperclipai"],
        )
        self.assertEqual(pnpm.tool_paths("/bin", "", "gone"), ["/bin/gone"])

    def test_stable_reads_the_latest_tag_only(self):
        document = {
            "dist-tags": {"latest": "2.0.0", "nightly": "3.0.0-nightly.1"},
            "time": {"2.0.0": "2026-12-01T00:00:00Z", "3.0.0-nightly.1": "2026-12-20T00:00:00Z"},
        }
        seen = []
        version, published = pnpm.stable(lambda url: seen.append(url) or document, "paperclipai")
        self.assertEqual((version, published), ("2.0.0", "2026-12-01T00:00:00Z"))
        self.assertEqual(seen, ["https://registry.npmjs.org/paperclipai"])
        self.assertEqual(
            pnpm.stable(lambda url: {"dist-tags": {"latest": "1.0"}}, "x"), ("1.0", None)
        )
        with self.assertRaisesRegex(RuntimeError, "no latest dist-tag"):
            pnpm.stable(lambda url: {"dist-tags": {}}, "x")

    def test_commands_and_launchctl_state(self):
        self.assertEqual(
            pnpm.upgrade_command("/work", "paperclipai", "2.0.0"),
            ["pnpm", "--dir", "/work", "add", "-g", "paperclipai@2.0.0"],
        )
        self.assertEqual(
            pnpm.restart_command("ing.paperclip.paperclipai"),
            ["launchctl", "kickstart", "-k", f"gui/{os.getuid()}/ing.paperclip.paperclipai"],
        )
        lines = '\t\t"ing.paperclip.paperclipai" => enabled\n\t\t"other.job" => disabled\n'
        run = runner({("launchctl", "print-disabled"): (0, lines, "")})
        self.assertTrue(pnpm.service_enabled(run, "ing.paperclip.paperclipai"))
        self.assertFalse(pnpm.service_enabled(run, "other.job"))
        self.assertTrue(pnpm.service_enabled(run, "unlisted"))
        self.assertFalse(
            pnpm.service_enabled(runner({("launchctl",): (0, '"x" => true', "")}), "x")
        )
        with self.assertRaisesRegex(RuntimeError, "denied"):
            pnpm.service_enabled(runner({("launchctl",): (1, "", "denied")}), "x")

    def test_reported_reads_the_last_json_object(self):
        stdout = (
            "  Paperclip  \n"
            "Backup dir: /b\n"
            '{\n  "backupFile": "/b/paperclip-pre-upgrade-1.sql.gz",\n  "sizeBytes": 5\n}\n'
            "Backup completed.\n"
        )
        self.assertEqual(pnpm.reported(stdout, "backupFile"), "/b/paperclip-pre-upgrade-1.sql.gz")
        self.assertIsNone(pnpm.reported("no json here\n", "backupFile"))
        self.assertIsNone(pnpm.reported('{\n"other": "x"\n}\n', "backupFile"))
        self.assertIsNone(pnpm.reported('{\n"backupFile": 1\n}\n', "backupFile"))


if __name__ == "__main__":
    unittest.main()


class Go(unittest.TestCase):
    def test_bin_dir_binary_and_reconcile(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "blogwatcher").write_text("x", encoding="utf-8")
            r = runner({("go", "env"): (0, folder + "\n/tmp/gopath\n", "")})
            self.assertEqual(go.bin_dir(r), folder)
            self.assertEqual(
                go.binary(folder, "github.com/a/b/cmd/blogwatcher"), folder + "/blogwatcher"
            )
            entries = ({"name": "github.com/a/b/cmd/blogwatcher"},)
            self.assertEqual(go.reconcile(entries, r)["missing"], [])
        r = runner({("go", "env"): (0, "\n/tmp/gp1:/tmp/gp2\n", "")})
        self.assertEqual(go.bin_dir(r), "/tmp/gp1/bin")

    def test_version_reads_the_mod_line(self):
        out = (
            "/x/blogwatcher: go1.27.5\n"
            "\tpath\tgithub.com/Hyaxia/blogwatcher/cmd/blogwatcher\n"
            "\tmod\tgithub.com/Hyaxia/blogwatcher\tv0.0.4\th1:abc=\n"
        )
        r = runner({("go", "version", "-m"): (0, out, "")})
        self.assertEqual(
            go.version(r, "/x/blogwatcher"), ("github.com/Hyaxia/blogwatcher", "v0.0.4")
        )
        bare = runner({("go", "version", "-m"): (0, "/x/t: go1.27.5\n", "")})
        self.assertIsNone(go.version(bare, "/x/t"))

    def test_escape_proxy_latest_and_install_command(self):
        self.assertEqual(
            go.escape("github.com/Hyaxia/blogwatcher"), "github.com/!hyaxia/blogwatcher"
        )
        r = runner({("go", "env"): (0, "https://proxy.golang.org,direct\n", "")})
        self.assertEqual(go.proxy(r), "https://proxy.golang.org")
        direct = runner({("go", "env"): (0, "direct\n", "")})
        with self.assertRaises(RuntimeError):
            go.proxy(direct)
        seen = []

        def fetch(url):
            seen.append(url)
            return {"Version": "v0.0.4", "Time": "2026-08-31T18:27:23Z"}

        self.assertEqual(
            go.latest(fetch, "https://proxy.golang.org", "github.com/Hyaxia/blogwatcher"),
            ("v0.0.4", "2026-08-31T18:27:23Z"),
        )
        self.assertEqual(seen, ["https://proxy.golang.org/github.com/!hyaxia/blogwatcher/@latest"])
        with self.assertRaises(RuntimeError):
            go.latest(lambda url: {"error": "not found"}, "https://proxy.golang.org", "x/y")
        self.assertEqual(
            go.install_command("github.com/a/b/cmd/blogwatcher", "v0.1.0"),
            ["go", "install", "github.com/a/b/cmd/blogwatcher@v0.1.0"],
        )
