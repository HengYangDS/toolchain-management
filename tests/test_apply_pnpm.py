"""Apply for pnpm globals: the backup first, the health verify and the rollback."""

import json
import tempfile
import unittest
import unittest.mock
from datetime import UTC, datetime
from pathlib import Path

from support import load

from toolchain_management import apply as applying
from toolchain_management import plan

NOW = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)
OLD = "2026-12-01T00:00:00Z"
HEALTH = "http://127.0.0.1:3100/api/health"
BACKUP_OUTPUT = (
    'Paperclip\n{\n  "backupFile": "/b/paperclip-pre-upgrade-1.sql.gz",\n  "sizeBytes": 5\n}\n'
    "Backup completed.\n"
)


class PnpmHost:
    """A fake pnpm host: one global paperclipai, its LaunchAgent and health version."""

    def __init__(self, installed="1.0.0", latest="2.0.0", fail_backup=False, fail_health=0):
        self.installed = installed
        self.latest = latest
        self.health = installed
        self.fail_backup = fail_backup
        self.fail_health = fail_health
        self.calls: list[list[str]] = []

    def run(self, cmd, timeout, env=None):
        cmd = list(cmd)
        self.calls.append(cmd)
        if cmd[:2] == ["sysctl", "vm.swapusage"]:
            return 0, "total = 4.00G  used = 0.10G  free = 3.90G", ""
        if cmd[:2] == ["sysctl", "kern.memorystatus_vm_pressure_level"]:
            return 0, "kern.memorystatus_vm_pressure_level: 1", ""
        if cmd[0] == "pgrep":
            return 1, "", ""
        if cmd[:2] == ["pnpm", "ls"]:
            dependencies = (
                {"paperclipai": {"version": self.installed, "path": "/g/paperclipai"}}
                if self.installed
                else {}
            )
            return 0, json.dumps([{"path": "/g/v11", "dependencies": dependencies}]), ""
        if cmd[:3] == ["pnpm", "bin", "-g"]:
            return 0, "/Users/x/Library/pnpm\n", ""
        if cmd[:2] == ["launchctl", "print-disabled"]:
            return 0, '\t\t"ing.paperclip.paperclipai" => enabled\n', ""
        if cmd[:2] == ["launchctl", "kickstart"]:
            self.health = self.installed
            return 0, "", ""
        if cmd[0] == "pnpm" and "add" in cmd:
            self.installed = cmd[-1].split("@")[1]
            return 0, "added 1 package", ""
        if cmd[0].endswith("/paperclipai") and "db:backup" in cmd:
            if self.fail_backup:
                return 1, "", "Backup failed."
            return 0, BACKUP_OUTPUT, ""
        raise AssertionError(f"unexpected {cmd}")

    def fetch(self, url):
        if url == HEALTH:
            if self.fail_health:
                self.fail_health -= 1
                raise OSError("connection refused")
            return {"version": self.health}
        return {
            "dist-tags": {"latest": self.latest},
            "time": {self.latest: OLD, "1.0.0": OLD},
        }


class PnpmApply(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def env(self, host):
        catalog = load(
            self.root / "catalog",
            {
                "pnpm": [
                    {
                        "name": "paperclipai",
                        "service": {
                            "label": "ing.paperclip.paperclipai",
                            "health": HEALTH,
                            "version_field": "version",
                            "backup": {
                                "command": [
                                    "~/Library/pnpm/paperclipai",
                                    "db:backup",
                                    "-c",
                                    "~/cfg.json",
                                    "--json",
                                ],
                                "file_field": "backupFile",
                            },
                        },
                    }
                ]
            },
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
            fetch=host.fetch,
            post=lambda url, payload: {"vulns": []},
            gh=lambda path: [],
            now=NOW,
            age_hours=24,
        )

    def apply(self, host):
        env = self.env(host)
        request = {"kind": "upgrade", "targets": ["pnpm:paperclipai"], "packages": []}
        built = plan.build(env, request)
        path = plan.write(env, built)
        result = applying.run(env, str(path), built["digest"], "host-supply-chain", frozenset(), "")
        return env, result

    def test_pnpm_apply_backs_up_installs_restarts_and_reads_health(self):
        host = PnpmHost()
        _, result = self.apply(host)
        self.assertEqual(result["status"], "ok", result)
        (action,) = result["actions"]
        self.assertEqual([run["command"] for run in action["runs"]], action["commands"])
        self.assertEqual(
            action["verify"], {"ok": True, "detail": "paperclipai 2.0.0, service reports 2.0.0"}
        )
        self.assertEqual((host.installed, host.health), ("2.0.0", "2.0.0"))

    def test_a_failed_backup_stops_before_the_install(self):
        host = PnpmHost(fail_backup=True)
        _, result = self.apply(host)
        self.assertEqual(result["status"], "failed")
        (action,) = result["actions"]
        self.assertEqual(action["status"], "failed")
        self.assertEqual(len(action["runs"]), 1)
        self.assertIn("db:backup", action["runs"][0]["command"])
        self.assertEqual(host.installed, "1.0.0")
        self.assertFalse(any(c[:2] == ["launchctl", "kickstart"] for c in host.calls))

    def test_health_reporting_another_version_fails_verify(self):
        host = PnpmHost()
        host.run = self.stale(host)
        _, result = self.apply(host)
        self.assertEqual(result["status"], "verify_failed")
        detail = result["actions"][0]["verify"]["detail"]
        self.assertIn("service reports 1.0.0, wanted 2.0.0", detail)

    def stale(self, host):
        run = host.run

        def keep_old(cmd, timeout, env=None):
            if list(cmd)[:2] == ["launchctl", "kickstart"]:
                host.calls.append(list(cmd))
                return 0, "", ""
            return run(cmd, timeout, env)

        return keep_old

    def test_health_is_retried_while_the_service_starts(self):
        host = PnpmHost(fail_health=2)
        with unittest.mock.patch.object(applying, "HEALTH_INTERVAL", 0):
            _, result = self.apply(host)
        self.assertEqual(result["status"], "ok", result)
        self.assertEqual(host.fail_health, 0)

    def test_health_that_never_answers_fails_verify(self):
        host = PnpmHost(fail_health=10**6)
        with (
            unittest.mock.patch.object(applying, "HEALTH_WAIT", 0),
            unittest.mock.patch.object(applying, "HEALTH_INTERVAL", 0),
        ):
            _, result = self.apply(host)
        self.assertEqual(result["status"], "verify_failed")
        self.assertIn("health read failed", result["actions"][0]["verify"]["detail"])

    def test_rollback_plan_and_apply_for_pnpm(self):
        host = PnpmHost()
        env, applied = self.apply(host)
        self.assertEqual(applied["status"], "ok")
        rollback = plan.build(env, {"kind": "rollback", "receipt": applied["id"]})
        (action,) = rollback["actions"]
        self.assertEqual(action["to"], "1.0.0")
        self.assertTrue(any("/b/paperclip-pre-upgrade-1.sql.gz" in n for n in action["notes"]))
        path = plan.write(env, rollback)
        back = applying.run(
            env, str(path), rollback["digest"], "host-supply-chain", frozenset(), ""
        )
        self.assertEqual(back["status"], "ok", back)
        self.assertEqual((host.installed, host.health), ("1.0.0", "1.0.0"))


if __name__ == "__main__":
    unittest.main()
