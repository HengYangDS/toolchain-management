"""The command line: catalog discovery, actor gating and exit codes, with the host replaced."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from support import runner, write_catalog

from toolchain_management import cli


class Cli(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = write_catalog(Path(self.folder.name) / "catalog", {"taps": [{"name": "a/b"}]})

    def tearDown(self):
        self.folder.cleanup()

    def call(
        self, *argv: str, replies: dict | None = None, calls: list | None = None
    ) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        run = runner(replies or {}, calls)
        with (
            mock.patch("toolchain_management.process.run", run),
            mock.patch("toolchain_management.process.fetch_json", lambda url: {}),
            mock.patch("toolchain_management.process.gh_json", lambda path: []),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            code = cli.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_a_catalog_that_cannot_be_loaded_is_a_usage_error(self):
        (self.root / "policy.toml").write_text("[age]\nsource = 1\n", encoding="utf-8")
        code, _, err = self.call("reconcile", "--catalog", str(self.root))
        self.assertEqual(code, 2)
        self.assertIn("cannot load the catalog: policy.toml:", err)

    def test_the_configuration_file_names_the_catalog(self):
        config = Path(self.folder.name) / "xdg" / "toolchain-management"
        config.mkdir(parents=True)
        (config / "config.toml").write_text('catalog = "../../catalog"\n', encoding="utf-8")
        with mock.patch.dict("os.environ", {"XDG_CONFIG_HOME": str(config.parent)}):
            code, out, _ = self.call("export", "brewfile")
        self.assertEqual(code, 0)
        self.assertIn('tap "a/b"\n', out)

    def test_reconcile_exits_one_when_the_host_differs(self):
        args = ("reconcile", "--catalog", str(self.root), "--channel", "tap")
        self.assertEqual(self.call(*args, replies={("brew", "tap"): (0, "a/b\n", "")})[0], 0)
        code, out, _ = self.call(*args, "--json", replies={("brew", "tap"): (0, "", "")})
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["channels"]["tap"]["missing"], ["a/b"])

    def test_status_exits_one_when_a_channel_differs(self):
        replies = {(): (1, "", "not installed")}
        code, out, _ = self.call("status", "--catalog", str(self.root), replies=replies)
        self.assertEqual(code, 1)
        self.assertIn("Owned elsewhere:", out)

    def test_status_exit_reflects_ownership_discovery(self):
        reconciled = {"generated_at": "2026-12-20T00:00:00+00:00", "catalog": "c", "channels": {}}
        unclaimed = {
            "apps": [{"path": "/Applications/Orphan.app"}],
            "executables": [],
            "errors": [],
        }
        with (
            mock.patch("toolchain_management.reconcile.reconcile", lambda *a, **k: reconciled),
            mock.patch("toolchain_management.ownership.discover", lambda *a, **k: unclaimed),
        ):
            code, out, _ = self.call("status", "--catalog", str(self.root))
        self.assertEqual(code, 1)
        self.assertIn("Unclaimed apps (1):", out)
        claimed = {"apps": [], "executables": [], "errors": []}
        with (
            mock.patch("toolchain_management.reconcile.reconcile", lambda *a, **k: reconciled),
            mock.patch("toolchain_management.ownership.discover", lambda *a, **k: claimed),
        ):
            code, out, _ = self.call("status", "--catalog", str(self.root))
        self.assertEqual(code, 0)
        self.assertIn("Ownership discovery: nothing unclaimed", out)

    def census(self, *extra: str, calls: list | None = None, age=(0, "24h\n", "")):
        replies = {
            ("mise", "settings"): age,
            ("brew", "update"): (0, "", ""),
            ("brew", "outdated"): (0, '{"formulae": [], "casks": []}', ""),
        }
        return self.call(
            "census",
            "--catalog",
            str(self.root),
            "--channel",
            "homebrew",
            *extra,
            replies=replies,
            calls=calls,
        )

    def test_census_refreshes_only_for_a_declared_actor(self):
        calls = []
        self.assertEqual(self.census("--actor", "host-supply-chain", calls=calls)[0], 0)
        self.assertIn(["brew", "update", "--quiet"], calls)
        calls.clear()
        code, out, err = self.census("--actor", "someone", "--json", calls=calls)
        self.assertEqual(code, 0)
        self.assertNotIn(["brew", "update", "--quiet"], calls)
        self.assertIn("someone is not in execution.actors", err)
        self.assertFalse(json.loads(out)["channels"]["homebrew"]["refreshed"])

    def test_census_exit_codes(self):
        self.assertEqual(self.census(age=(1, "", "no mise"))[0], 1)
        replies = {("mise", "settings"): (0, "24h\n", ""), ("brew", "outdated"): (1, "", "broken")}
        code, out, _ = self.call(
            "census", "--catalog", str(self.root), "--channel", "homebrew", replies=replies
        )
        self.assertEqual(code, 1)
        self.assertIn("homebrew: cannot be read: broken", out)

    def test_plan_needs_a_state_dir_and_finds_nothing_to_do(self):
        args = ("plan", "upgrade", "--catalog", str(self.root))
        code, _, err = self.call(*args)
        self.assertEqual(code, 2)
        self.assertIn("state_dir is required", err)
        policy = {
            "age": {"source": "mise:minimum_release_age"},
            "execution": {
                "actors": ["host-supply-chain"],
                "state_dir": str(Path(self.folder.name) / "state"),
            },
        }
        write_catalog(self.root, {"taps": [{"name": "a/b"}]}, policy)
        replies = {("mise", "settings", "get"): (0, "24h\n", "")}
        code, out, _ = self.call(*args, "--json", replies=replies)
        self.assertEqual(code, 0)
        result = json.loads(out)
        self.assertEqual(result["actions"], [])
        self.assertEqual(len(result["digest"]), 64)
        code, out, _ = self.call(*args, replies=replies)
        self.assertEqual(code, 0)
        self.assertIn("Nothing to do.", out)

    def test_plan_reports_unreadable_package_manager_output_as_a_usage_error(self):
        policy = {
            "age": {"source": "mise:minimum_release_age"},
            "execution": {
                "actors": ["host-supply-chain"],
                "state_dir": str(Path(self.folder.name) / "state"),
            },
        }
        write_catalog(
            self.root,
            {"mise": [{"name": "npm", "version": "12.2.3"}], "npm": [{"name": "oh"}]},
            policy,
        )
        replies = {
            ("mise", "settings", "get"): (0, "24h\n", ""),
            ("mise", "which", "npm"): (0, "/opt/mise/npm\n", ""),
            ("/opt/mise/npm", "outdated"): (1, "npm warn\nnot json", ""),
        }
        code, _, err = self.call("plan", "upgrade", "--catalog", str(self.root), replies=replies)
        self.assertEqual(code, 2)
        self.assertIn("cannot plan: npm outdated returned invalid JSON", err)

    def test_apply_needs_the_shown_digest_and_a_declared_actor(self):
        policy = {
            "age": {"source": "mise:minimum_release_age"},
            "execution": {
                "actors": ["host-supply-chain"],
                "state_dir": str(Path(self.folder.name) / "state"),
            },
        }
        write_catalog(self.root, {}, policy)
        replies = {("mise", "settings", "get"): (0, "24h\n", "")}
        args = (
            "apply",
            "a" * 64,
            "--expect-digest",
            "a" * 64,
            "--actor",
            "host-supply-chain",
            "--catalog",
            str(self.root),
        )
        code, _, err = self.call(*args, replies=replies)
        self.assertEqual(code, 2)
        self.assertIn("cannot apply", err)


if __name__ == "__main__":
    unittest.main()
