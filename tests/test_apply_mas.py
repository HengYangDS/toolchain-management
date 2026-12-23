"""Apply for App Store apps: the bundle-version verify, the running-app gate and no rollback."""

import json
import plistlib
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest import mock

from support import load

from toolchain_management import apply as applying
from toolchain_management import plan

NOW = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)
TASKA = {"adamID": 6741809383, "name": "Taska", "version": "2.5"}


class MasHost:
    """A fake App Store host: one outdated app whose bundle an upgrade replaces.

    The app leaves the mas list with its old bundle, as WPS Office did on 2026-12-23 while
    Spotlight had not yet indexed the new one.
    """

    def __init__(self, root, stuck=False, fail=False, running=False):
        self.plist = root / "Taska.app" / "Contents" / "Info.plist"
        self.plist.parent.mkdir(parents=True)
        self.write("2.5")
        self.listed = [{**TASKA, "path": str(root / "Taska.app")}]
        self.clock = NOW
        self.stuck = stuck
        self.fail = fail
        self.running = running
        self.calls: list[list[str]] = []

    def write(self, version):
        self.plist.write_bytes(plistlib.dumps({"CFBundleShortVersionString": version}))

    def run(self, cmd, timeout, env=None):
        cmd = list(cmd)
        self.calls.append(cmd)
        if cmd[:2] == ["sysctl", "vm.swapusage"]:
            return 0, "total = 4.00G  used = 0.10G  free = 3.90G", ""
        if cmd[:2] == ["sysctl", "kern.memorystatus_vm_pressure_level"]:
            return 0, "kern.memorystatus_vm_pressure_level: 1", ""
        if cmd[0] == "ps":
            app = f" 4242 {self.plist.parent}/MacOS/Taska\n"
            return 0, app if self.running else "    1 /sbin/launchd\n", ""
        if cmd[:2] == ["mdutil", "-s"]:
            return 0, "/:\n\tIndexing enabled.\n", ""
        if cmd[:3] == ["mas", "list", "--json"]:
            return 0, "".join(json.dumps(app) + "\n" for app in self.listed), ""
        if cmd[:3] == ["mas", "outdated", "--json"]:
            return 0, json.dumps({**self.listed[0], "newVersion": "2.5.1"}) + "\n", ""
        if cmd[:2] == ["mas", "upgrade"]:
            if self.fail:
                return 1, "", "TLS error"
            self.clock += timedelta(seconds=156)
            if not self.stuck:
                self.write("2.5.1")
                self.listed = []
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
        host = MasHost(self.root)
        env, result = self.apply(host)
        self.assertEqual(result["status"], "ok", result)
        self.assertEqual(result["actions"][0]["verify"], {"ok": True, "detail": "Taska 2.5.1"})
        with self.assertRaises(plan.PlanError) as ctx:
            plan.build(env, {"kind": "rollback", "receipt": result["id"]})
        self.assertIn("no rollback offered", str(ctx.exception))

    def test_an_unchanged_bundle_fails_verify(self):
        host = MasHost(self.root, stuck=True)
        _, result = self.apply(host)
        self.assertEqual(result["status"], "verify_failed")
        self.assertIn("2.5, wanted 2.5.1", result["actions"][0]["verify"]["detail"])

    def test_an_unreadable_bundle_fails_verify(self):
        for text in (b"", b"<plist><dict>", plistlib.dumps(["2.5.1"])):
            with self.subTest(text=text), tempfile.TemporaryDirectory() as folder:
                host = MasHost(Path(folder), stuck=True)
                host.plist.write_bytes(text)
                _, result = self.apply(host)
                self.assertEqual(result["status"], "verify_failed")
                self.assertIn("cannot verify", result["actions"][0]["verify"]["detail"])

    def test_a_run_records_the_time_its_command_started(self):
        host = MasHost(self.root)
        with mock.patch.object(applying, "datetime") as clock:
            clock.now.side_effect = lambda zone: host.clock
            _, result = self.apply(host)
        self.assertEqual(result["actions"][0]["runs"][0]["started_at"], NOW.isoformat())

    def test_a_running_app_refuses_the_batch(self):
        host = MasHost(self.root, running=True)
        _, result = self.apply(host)
        self.assertEqual(result["status"], "refused")
        gate = next(g for g in result["gates"] if g["gate"] == "app-running")
        self.assertIn("pid 4242", gate["detail"])
        self.assertNotIn(["mas", "upgrade", "6741809383"], host.calls)

    def test_a_failed_action_reports_no_rollback(self):
        host = MasHost(self.root, fail=True)
        _, result = self.apply(host)
        self.assertEqual(result["status"], "failed")
        text = applying.report(result)
        self.assertIn("no rollback is offered for them", text)
        self.assertNotIn("Plan rollback", text)


if __name__ == "__main__":
    unittest.main()
