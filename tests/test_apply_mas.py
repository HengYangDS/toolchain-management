"""Apply for App Store apps: the installed-version verify, the running-app gate and no rollback."""

import json
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path

from support import load

from toolchain_management import apply as applying
from toolchain_management import plan

NOW = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)
TASKA = {
    "adamID": 6741809383,
    "name": "Taska",
    "version": "2.5",
    "path": "/System/Volumes/Data/Applications/Taska.app",
}


class MasHost:
    """A fake App Store host: one outdated app whose list entry moves on upgrade."""

    def __init__(self, stuck=False, fail=False, running=False):
        self.installed = dict(TASKA)
        self.stuck = stuck
        self.fail = fail
        self.running = running
        self.calls: list[list[str]] = []

    def run(self, cmd, timeout, env=None):
        cmd = list(cmd)
        self.calls.append(cmd)
        if cmd[:2] == ["sysctl", "vm.swapusage"]:
            return 0, "total = 4.00G  used = 0.10G  free = 3.90G", ""
        if cmd[:2] == ["sysctl", "kern.memorystatus_vm_pressure_level"]:
            return 0, "kern.memorystatus_vm_pressure_level: 1", ""
        if cmd[0] == "pgrep":
            return (0, "4242\n", "") if self.running and "Taska" in cmd[-1] else (1, "", "")
        if cmd[:2] == ["mdutil", "-s"]:
            return 0, "/:\n\tIndexing enabled.\n", ""
        if cmd[:3] == ["mas", "list", "--json"]:
            return 0, json.dumps(self.installed) + "\n", ""
        if cmd[:3] == ["mas", "outdated", "--json"]:
            return 0, json.dumps({**self.installed, "newVersion": "2.5.1"}) + "\n", ""
        if cmd[:2] == ["mas", "upgrade"]:
            if self.fail:
                return 1, "", "TLS error"
            if not self.stuck:
                self.installed["version"] = "2.5.1"
            return 0, "", ""
        raise AssertionError(f"unexpected {cmd}")


class MasApply(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def env(self, host):
        catalog = load(
            self.root / "catalog",
            {"mas": [{"name": "Taska", "id": 6741809383}]},
            {
                "age": {"source": "mise:minimum_release_age", "advisories": ["osv"]},
                "execution": {
                    "actors": ["host-supply-chain"],
                    "state_dir": str(self.root / "state"),
                },
                "preflight": {
                    "max_swap_used_gib": 32,
                    "memory_pressure_level": 1,
                    "host_admission_dir": str(self.root / "admission"),
                    "proof_bound_tools": [],
                    "coordinate": [],
                },
            },
        )
        return plan.Env(
            catalog=catalog,
            state_dir=self.root / "state",
            run=host.run,
            fetch=lambda url: {},
            post=lambda url, payload: {"vulns": []},
            gh=lambda path: [],
            now=NOW,
            age_hours=24,
        )

    def apply(self, host):
        env = self.env(host)
        built = plan.build(env, {"kind": "upgrade", "targets": ["mas:Taska"], "packages": []})
        path = plan.write(env, built)
        result = applying.run(env, str(path), built["digest"], "host-supply-chain", frozenset(), "")
        return env, result

    def test_mas_apply_upgrades_and_verifies(self):
        host = MasHost()
        env, result = self.apply(host)
        self.assertEqual(result["status"], "ok", result)
        self.assertEqual(result["actions"][0]["verify"], {"ok": True, "detail": "Taska 2.5.1"})
        self.assertEqual(host.installed["version"], "2.5.1")
        with self.assertRaises(plan.PlanError) as ctx:
            plan.build(env, {"kind": "rollback", "receipt": result["id"]})
        self.assertIn("no rollback offered", str(ctx.exception))

    def test_a_stale_list_fails_verify(self):
        host = MasHost(stuck=True)
        _, result = self.apply(host)
        self.assertEqual(result["status"], "verify_failed")
        self.assertIn("2.5, wanted 2.5.1", result["actions"][0]["verify"]["detail"])

    def test_a_running_app_refuses_the_batch(self):
        host = MasHost(running=True)
        _, result = self.apply(host)
        self.assertEqual(result["status"], "refused")
        gate = next(g for g in result["gates"] if g["gate"] == "app-running")
        self.assertIn("pid 4242", gate["detail"])
        self.assertNotIn(["mas", "upgrade", "6741809383"], host.calls)

    def test_a_failed_action_reports_no_rollback(self):
        host = MasHost(fail=True)
        _, result = self.apply(host)
        self.assertEqual(result["status"], "failed")
        text = applying.report(result)
        self.assertIn("no rollback is offered for them", text)
        self.assertNotIn("Plan rollback", text)


if __name__ == "__main__":
    unittest.main()
