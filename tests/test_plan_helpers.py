"""Channel helper tests for plan: uv flags and commands, npm and mise helpers, OSV query."""

import json
import tempfile
import unittest
from pathlib import Path

from plan_fixtures import OLD, fake_run

from toolchain_management import advisories
from toolchain_management.channels import mise, npm, uv


class UvHelpers(unittest.TestCase):
    def test_option_flags_cover_the_receipt_keys(self):
        options = {
            "index-url": "https://a/simple",
            "index": [
                {"url": "https://b/simple", "default": True},
                {"url": "https://c", "explicit": True},
            ],
            "keyring-provider": "subprocess",
            "prerelease": "disallow",
            "prerelease-package": {"opentelemetry-api": "allow"},
            "exclude-newer": "2026-12-13T11:40:07Z",
            "exclude-newer-span": "PT24H",
            "exclude-newer-package": {"x": "24h"},
            "no-build": True,
            "no-build-false": False,
            "link-mode": "clone",
            "find-links": ["https://d", "https://e"],
        }
        del options["no-build-false"]
        flags = uv.option_flags(options)
        self.assertEqual(
            flags,
            [
                "--index-url",
                "https://a/simple",
                "--default-index",
                "https://b/simple",
                "--index",
                "https://c",
                "--keyring-provider",
                "subprocess",
                "--prerelease",
                "disallow",
                "--prerelease-package",
                "opentelemetry-api=allow",
                "--exclude-newer",
                "PT24H",
                "--exclude-newer-package",
                "x=24h",
                "--no-build",
                "--link-mode",
                "clone",
                "--find-links",
                "https://d",
                "--find-links",
                "https://e",
            ],
        )
        replaced = uv.option_flags(options, replace_newer="24h")
        self.assertIn("--exclude-newer", replaced)
        self.assertEqual(replaced[-2:], ["--exclude-newer", "24h"])
        self.assertNotIn("PT24H", replaced)
        self.assertEqual(
            uv.option_flags({"exclude-newer": "2026-12-13T11:40:07Z"}),
            ["--exclude-newer", "2026-12-13T11:40:07Z"],
        )
        self.assertEqual(uv.option_flags({"no-build": False}), [])
        with self.assertRaisesRegex(RuntimeError, "no known flag"):
            uv.option_flags({"mystery": 1})

    def test_commands_and_pins(self):
        tool = {
            "requirements": [
                {"name": "alpha", "extras": ["mcp", "sql"], "specifier": "==1.0.0"},
                {"name": "gamma"},
            ],
            "python": "/usr/bin/python3",
        }
        options = {"link-mode": "clone"}
        replay = uv.replay_command(tool, options, "/c.txt", None)
        self.assertEqual(
            replay,
            [
                "uv",
                "tool",
                "install",
                "--force",
                "alpha[mcp,sql]==1.0.0",
                "--with",
                "gamma",
                "--constraints",
                "/c.txt",
                "--python",
                "/usr/bin/python3",
                "--link-mode",
                "clone",
            ],
        )
        self.assertNotIn("--overrides", replay)
        upgrade = uv.upgrade_command(
            tool, options, "alpha", "alpha==2.0.0", "/pins.txt", "/o.txt", "24h"
        )
        self.assertEqual(
            upgrade,
            [
                "uv",
                "tool",
                "install",
                "--force",
                "alpha==2.0.0",
                "--with",
                "gamma",
                "--constraints",
                "/pins.txt",
                "--overrides",
                "/o.txt",
                "--python",
                "/usr/bin/python3",
                "--link-mode",
                "clone",
                "--exclude-newer",
                "24h",
            ],
        )
        moved = uv.upgrade_command(
            {"requirements": [{"name": "alpha"}, {"name": "beta", "specifier": "==1.0.0"}]},
            {},
            "alpha",
            "alpha==2.0.0",
            "/pins.txt",
            None,
            "24h",
            {"beta": "beta==1.1.0"},
        )
        self.assertEqual(
            moved[:7],
            ["uv", "tool", "install", "--force", "alpha==2.0.0", "--with", "beta==1.1.0"],
        )
        reordered = uv.replay_command(
            {"requirements": [{"name": "gamma"}, {"name": "alpha", "specifier": "==1.0.0"}]},
            {},
            None,
            None,
            "alpha",
        )
        self.assertEqual(
            reordered,
            ["uv", "tool", "install", "--force", "alpha==1.0.0", "--with", "gamma"],
        )
        gone = uv.upgrade_command(
            {"requirements": [{"name": "alpha"}], "python": "/nonexistent/python3.14"},
            {},
            "alpha",
            "alpha==2.0.0",
            "/pins.txt",
            None,
            "24h",
        )
        self.assertNotIn("--python", gone)
        with tempfile.TemporaryDirectory() as tmp:
            interpreter = Path(tmp) / "python3"
            interpreter.write_text("#!/bin/sh\n", encoding="utf-8")
            interpreter.chmod(0o755)
            self.assertEqual(uv.receipt_python({"python": str(interpreter)}), str(interpreter))
            self.assertEqual(uv.dropped_python({"python": str(interpreter)}), None)
            plain = Path(tmp) / "plain"
            plain.write_text("", encoding="utf-8")
            self.assertIsNone(uv.receipt_python({"python": str(plain)}))
            self.assertEqual(uv.dropped_python({"python": str(plain)}), str(plain))
            self.assertIsNone(uv.receipt_python({"python": tmp}))
            self.assertEqual(uv.dropped_python({"python": tmp}), tmp)
        for request in ("3.12", "3.13", "cpython@3.14"):
            self.assertEqual(uv.receipt_python({"python": request}), request)
            self.assertIsNone(uv.dropped_python({"python": request}))
        requested = {"requirements": [{"name": "alpha"}], "python": "3.12"}
        upgrade_request = uv.upgrade_command(
            requested, {}, "alpha", "alpha==2.0.0", "/pins.txt", None, "24h"
        )
        self.assertEqual(upgrade_request[upgrade_request.index("--python") + 1], "3.12")
        replay_request = uv.replay_command(requested, {}, None, None)
        self.assertEqual(replay_request[replay_request.index("--python") + 1], "3.12")
        self.assertIsNone(uv.receipt_python({"python": " "}))
        self.assertEqual(uv.receipt_python({"python": "~/py"}), "~/py")
        self.assertIsNone(uv.receipt_python({"python": "/nonexistent/python3.14"}))
        self.assertEqual(
            uv.dropped_python({"python": "/nonexistent/python3.14"}), "/nonexistent/python3.14"
        )
        self.assertIsNone(uv.receipt_python({}))
        self.assertIsNone(uv.dropped_python({}))
        self.assertIsNone(uv.receipt_python({"python": 3}))
        self.assertIsNone(uv.dropped_python({"python": 3}))
        self.assertNotIn(
            "--python",
            uv.replay_command(
                {"requirements": [{"name": "alpha"}], "python": "/nonexistent/python3.14"},
                {},
                None,
                None,
            ),
        )
        self.assertTrue(uv.exact_pin("==1.2.3"))
        self.assertFalse(uv.exact_pin("<2"))
        self.assertFalse(uv.exact_pin(None))
        compile_cmd = uv.compile_command(
            "r.in", "p.txt", ["alpha", "beta"], "/usr/bin/python3", {}, "24h"
        )
        self.assertEqual(
            compile_cmd,
            [
                "uv",
                "pip",
                "compile",
                "r.in",
                "-o",
                "p.txt",
                "-P",
                "alpha",
                "-P",
                "beta",
                "--python",
                "/usr/bin/python3",
                "--exclude-newer",
                "24h",
            ],
        )
        self.assertEqual(
            uv.parse_pins("# comment\nbeta==1.0.0  # via x\n\nalpha==2.0.0\n"),
            ["alpha==2.0.0", "beta==1.0.0"],
        )
        self.assertEqual(
            uv.main_requirement("alpha", {"name": "alpha", "extras": ["mcp"]}, "2.0.0"),
            "alpha[mcp]==2.0.0",
        )
        self.assertEqual(uv.main_requirement("alpha", None, "2.0.0"), "alpha==2.0.0")
        self.assertEqual(
            uv.main_requirement("alpha", {"name": "alpha", "extras": ["mcp"]}, None), "alpha[mcp]"
        )
        self.assertEqual(
            uv.pins_map(["alpha==1.0.0", "raw @ file:///x"]),
            {"alpha": "alpha==1.0.0", "raw @ file:///x": "raw @ file:///x"},
        )

    def test_npm_and_mise_helpers(self):
        self.assertEqual(
            npm.management_command("/npm", "oh", "2.0.0", False),
            ["/npm", "install", "-g", "oh@2.0.0"],
        )
        self.assertEqual(
            npm.management_command("npm", "oh", "2.0.0", True),
            ["npm", "install", "-g", "oh@2.0.0", "--allow-scripts", "oh"],
        )
        self.assertEqual(
            npm.tool_paths("/opt/homebrew", "oh"),
            ["/opt/homebrew/lib/node_modules/oh", "/opt/homebrew/bin/oh"],
        )
        installed = npm.installed(
            "npm",
            fake_run(
                {
                    ("npm", "ls"): (
                        0,
                        json.dumps(
                            {
                                "dependencies": {
                                    "oh": {"version": "1.0.0"},
                                    "npm": {"version": "11"},
                                    "gone": {"missing": True},
                                }
                            }
                        ),
                        "",
                    )
                }
            ),
        )
        self.assertEqual(installed, {"oh": "1.0.0"})
        with self.assertRaisesRegex(RuntimeError, "boom"):
            npm.installed("npm", fake_run({("npm", "ls"): (0, "", "boom")}))
        with self.assertRaisesRegex(RuntimeError, "without JSON"):
            npm.installed("npm", fake_run({("npm", "ls"): (0, "", "")}))
        self.assertEqual(
            npm.prefix("npm", fake_run({("npm", "prefix"): (0, "/opt/homebrew\n", "")})),
            "/opt/homebrew",
        )
        self.assertEqual(
            mise.use_command("github:a/b", "latest"),
            ["mise", "-C", str(Path.home()), "use", "--global", "github:a/b@latest"],
        )
        self.assertEqual(
            mise.latest("github:a/b", fake_run({("mise", "latest"): (0, "0.30.0\n0.31.0\n", "")})),
            "0.31.0",
        )
        self.assertEqual(
            mise.excludes(fake_run({("mise", "settings"): (0, '["github:a/b"]', "")})),
            ["github:a/b"],
        )
        self.assertEqual(mise.excludes(fake_run({("mise", "settings"): (0, "oops", "")})), [])
        with self.assertRaises(RuntimeError):
            mise.global_config(fake_run({("mise", "-C"): (0, "[]", "")}))

        def releases(path):
            return [{"tag_name": "v0.31.0", "published_at": OLD}]

        self.assertEqual(
            mise.publish_time(lambda u: {"time": {"2.0.0": OLD}}, releases, "github:a/b", "0.31.0"),
            OLD,
        )
        self.assertEqual(
            mise.publish_time(lambda u: {"time": {"2.0.0": OLD}}, releases, "npm", "2.0.0"), OLD
        )
        with self.assertRaises(RuntimeError):
            mise.publish_time(lambda u: {}, releases, "github:a/b", "9.9.9")
        with self.assertRaises(RuntimeError):
            mise.publish_time(lambda u: {}, releases, "core:python", "3.14")

    def test_advisory_query(self):
        calls = []

        def post(url, payload):
            calls.append((url, payload))
            return {"vulns": [{"id": "GHSA-2"}, {"id": "GHSA-1"}, {"no": 1}]}

        self.assertEqual(advisories.query("uv", "alpha", "2.0.0", post), ["GHSA-1", "GHSA-2"])
        self.assertEqual(
            calls[0][1], {"version": "2.0.0", "package": {"name": "alpha", "ecosystem": "PyPI"}}
        )
        self.assertEqual(advisories.query("mise", "x", "1", post), [])
        self.assertEqual(advisories.query("npm", "oh", "2.0.0", lambda u, p: "odd"), [])
