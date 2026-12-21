"""Apply Homebrew: version verification, failure report and formula rollback, with a fake host."""

import json
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path

from support import load

from toolchain_management import apply as applying
from toolchain_management import plan

NOW = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)


class HomebrewVerify(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def env(self, run, tools=None):
        return plan.Env(
            catalog=load(
                self.root / "catalog",
                tools or {"uv": [{"name": "alpha"}]},
                {"age": {"source": "mise:minimum_release_age"}, "execution": {"actors": ["a"]}},
            ),
            state_dir=self.root / "state",
            run=run,
            fetch=lambda u: {},
            post=lambda u, p: {},
            gh=lambda p: [],
            now=NOW,
            age_hours=24,
        )

    def test_homebrew_verify_reads_the_version_and_bundles(self):
        bundle = self.root / "Applications" / "Orca.app"
        bundle.mkdir(parents=True)
        replies = {
            ("brew", "info", "--json=v2", "--formula", "jq"): (
                0,
                json.dumps({"formulae": [{"installed": [{"version": "1.8"}]}]}),
                "",
            ),
            ("brew", "info", "--json=v2", "--formula", "old"): (
                0,
                json.dumps({"formulae": [{"installed": [{"version": "1.7"}]}]}),
                "",
            ),
            ("brew", "info", "--json=v2", "--formula", "kept"): (
                0,
                json.dumps({"formulae": [{"installed": [{"version": "1.7"}, {"version": "1.8"}]}]}),
                "",
            ),
            ("brew", "info", "--json=v2", "--formula", "gone"): (1, "", "No available formula"),
            ("brew", "info", "--json=v2", "--cask", "orca"): (
                0,
                json.dumps({"casks": [{"installed": "1.4.1"}]}),
                "",
            ),
            ("brew", "info", "--json=v2", "--cask", "absent"): (
                0,
                json.dumps({"casks": [{"installed": None}]}),
                "",
            ),
        }
        env = self.env(lambda cmd, t, e=None: replies[tuple(cmd[: len(cmd)])])
        formula = {
            "channel": "formula",
            "verify": {"installed": "1.8", "name": "jq", "kind": "formula"},
        }
        self.assertEqual(applying.verify(env, formula), (True, "jq 1.8"))
        kept = {
            "channel": "formula",
            "verify": {"installed": "1.8", "name": "kept", "kind": "formula"},
        }
        self.assertEqual(applying.verify(env, kept), (True, "kept 1.8"))
        stale = {
            "channel": "formula",
            "verify": {"installed": "1.8", "name": "old", "kind": "formula"},
        }
        self.assertIn("installed 1.7, wanted 1.8", applying.verify(env, stale)[1])
        absent = {
            "channel": "formula",
            "verify": {"installed": "1.8", "name": "gone", "kind": "formula"},
        }
        self.assertIn("installed None", applying.verify(env, absent)[1])
        cask = {
            "channel": "cask",
            "verify": {
                "installed": "1.4.1",
                "name": "orca",
                "kind": "cask",
                "bundles": [str(bundle)],
            },
        }
        self.assertEqual(applying.verify(env, cask), (True, "orca 1.4.1, 1 bundle(s) present"))
        missing = {**cask, "verify": {**cask["verify"], "bundles": [str(self.root / "Gone.app")]}}
        self.assertIn("missing bundle(s)", applying.verify(env, missing)[1])
        absent_cask = {
            "channel": "cask",
            "verify": {"installed": "1.4.1", "name": "absent", "kind": "cask"},
        }
        self.assertIn("installed None", applying.verify(env, absent_cask)[1])

    def test_homebrew_failure_report_names_the_rollback_and_the_cask_refusal(self):
        def ran(key, channel, keg=None, status="ok"):
            state = {"installed": "1.7"} | ({"keg": keg} if keg else {})
            return {
                "key": key,
                "channel": channel,
                "state": state,
                "status": status,
                "from": "1.7",
                "to": "1.8",
                "runs": [{"command": ["brew", "upgrade"], "exit": 1, "stderr": "boom"}],
            }

        formula = {
            "id": "r1",
            "status": "failed",
            "gates": [],
            "checks": [],
            "actions": [ran("formula:jq", "formula", "/opt/homebrew/Cellar/jq/1.7", "failed")],
        }
        text = applying.report(formula)
        self.assertIn("Plan rollback r1 to undo.", text)
        self.assertIn(
            "Formula rollback needs the replaced keg: formula:jq (/opt/homebrew/Cellar/jq/1.7)",
            text,
        )
        self.assertIn("(exit 1: boom)", text)
        mixed = {
            **formula,
            "actions": [
                ran("uv:tool", "uv"),
                ran("formula:jq", "formula", "/opt/homebrew/Cellar/jq/1.7", "failed"),
                ran("formula:just", "formula", "/opt/homebrew/Cellar/just/1.59", "not_run"),
            ],
        }
        undo = applying.report(mixed).split("Apply stopped", 1)[1]
        self.assertIn("Plan rollback r1 to undo.", undo)
        self.assertIn("/opt/homebrew/Cellar/jq/1.7", undo)
        self.assertNotIn("/opt/homebrew/Cellar/just/1.59", undo)
        cask = {
            **formula,
            "actions": [ran("cask:orca", "cask", None, "failed")],
        }
        cask_text = applying.report(cask)
        self.assertIn("Homebrew cask rollback is not offered on this host", cask_text)
        self.assertNotIn("Plan rollback", cask_text)
        only_cask_and_formula = {
            **formula,
            "actions": [
                ran("formula:jq", "formula", "/opt/homebrew/Cellar/jq/1.7"),
                ran("cask:orca", "cask", None, "failed"),
            ],
        }
        both = applying.report(only_cask_and_formula).split("Apply stopped", 1)[1]
        self.assertIn("Plan rollback r1 to undo.", both)
        self.assertIn("Homebrew cask rollback is not offered on this host", both)


class BrewHost:
    """A fake Homebrew host: formula jq installed at 1.8 with its 1.7 keg kept."""

    def __init__(self, fail_uninstall=False):
        self.versions = ["1.8", "1.7"]
        self.fail_uninstall = fail_uninstall
        self.calls: list[list[str]] = []

    def run(self, cmd, timeout, env=None):
        cmd = list(cmd)
        self.calls.append(cmd)
        if cmd[:2] == ["sysctl", "vm.swapusage"]:
            return 0, "total = 4.00G  used = 0.10G  free = 3.90G", ""
        if cmd[:2] == ["sysctl", "kern.memorystatus_vm_pressure_level"]:
            return 0, "kern.memorystatus_vm_pressure_level: 1", ""
        if cmd[0] in ("pgrep", "lsof"):
            return 1, "", ""
        if cmd[:5] == ["brew", "info", "--json=v2", "--formula", "jq"]:
            installed = [{"version": version} for version in sorted(self.versions)]
            return 0, json.dumps({"formulae": [{"name": "jq", "installed": installed}]}), ""
        if cmd == ["brew", "uninstall", "--ignore-dependencies", "--formula", "jq"]:
            if self.fail_uninstall:
                return 1, "", "Error: cannot uninstall"
            self.versions = self.versions[1:]
            return 0, "", ""
        if cmd == ["brew", "link", "jq"]:
            return 0, "", ""
        raise AssertionError(f"unexpected {cmd}")


class HomebrewRollbackApply(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)
        self.keg = self.root / "Cellar" / "jq" / "1.7"
        self.keg.mkdir(parents=True)
        (self.root / "Cellar" / "jq" / "1.8").mkdir()
        folder = self.root / "state" / "receipts" / "r-hb"
        folder.mkdir(parents=True)
        (folder / "receipt.json").write_text(
            json.dumps(
                {
                    "id": "r-hb",
                    "actions": [
                        {
                            "channel": "formula",
                            "name": "jq",
                            "from": "1.7",
                            "to": "1.8",
                            "state": {"installed": "1.7", "keg": str(self.keg)},
                            "status": "ok",
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )

    def tearDown(self):
        self.folder.cleanup()

    def env(self, host):
        policy = {
            "age": {"source": "mise:minimum_release_age"},
            "execution": {"actors": ["host-supply-chain"], "state_dir": str(self.root / "state")},
            "preflight": {
                "max_swap_used_gib": 32,
                "memory_pressure_level": 1,
                "host_admission_dir": str(self.root / "admission"),
                "proof_bound_tools": [],
                "coordinate": [],
            },
        }
        return plan.Env(
            catalog=load(self.root / "catalog", {"formulae": [{"name": "jq"}]}, policy),
            state_dir=self.root / "state",
            run=host.run,
            fetch=lambda url: {},
            post=lambda url, payload: {"vulns": []},
            gh=lambda path: [],
            now=NOW,
            age_hours=24,
        )

    def test_formula_rollback_runs_both_commands_and_verifies(self):
        host = BrewHost()
        env = self.env(host)
        built = plan.build(env, {"kind": "rollback", "receipt": "r-hb"})
        path = plan.write(env, built)
        result = applying.run(env, str(path), built["digest"], "host-supply-chain", frozenset(), "")
        self.assertEqual(result["status"], "ok")
        (action,) = result["actions"]
        self.assertEqual(
            [item["command"] for item in action["runs"]],
            [
                ["brew", "uninstall", "--ignore-dependencies", "--formula", "jq"],
                ["brew", "link", "jq"],
            ],
        )
        self.assertEqual(action["commands"], [item["command"] for item in action["runs"]])
        self.assertEqual(action["verify"], {"ok": True, "detail": "jq 1.7"})
        self.assertEqual(host.versions, ["1.7"])
        self.assertIn("jq 1.7", applying.report(result))

    def test_formula_rollback_stops_at_the_first_failed_command(self):
        host = BrewHost(fail_uninstall=True)
        env = self.env(host)
        built = plan.build(env, {"kind": "rollback", "receipt": "r-hb"})
        path = plan.write(env, built)
        result = applying.run(env, str(path), built["digest"], "host-supply-chain", frozenset(), "")
        self.assertEqual(result["status"], "failed")
        (action,) = result["actions"]
        self.assertEqual(len(action["runs"]), 1)
        self.assertEqual(action["runs"][0]["exit"], 1)
        self.assertNotIn(["brew", "link", "jq"], host.calls)
        self.assertIn("Plan rollback", applying.report(result))


if __name__ == "__main__":
    unittest.main()
