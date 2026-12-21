"""Apply for Go tools: the installed binary's build info verify and the rollback."""

import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path

from support import load

from toolchain_management import apply as applying
from toolchain_management import plan

NOW = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)
OLD = "2026-12-01T00:00:00Z"
NAME = "github.com/Hyaxia/blogwatcher/cmd/blogwatcher"
MODULE = "github.com/Hyaxia/blogwatcher"


class GoHost:
    """A fake Go host: one global tool whose binary records a module version."""

    def __init__(self, installed="v0.0.4", latest="v0.1.0", stuck=False):
        self.installed = installed
        self.latest = latest
        self.stuck = stuck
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
        if cmd[:3] == ["go", "env", "GOBIN"]:
            return 0, f"{self.bin_dir}\n/tmp/gopath\n", ""
        if cmd[:3] == ["go", "env", "GOPROXY"]:
            return 0, "https://proxy.golang.org,direct\n", ""
        if cmd[:3] == ["go", "version", "-m"]:
            if not Path(cmd[3]).is_file():
                return 1, "", f"open {cmd[3]}: no such file"
            return (
                0,
                f"{cmd[3]}: go1.27.5\n\tpath\t{NAME}\n\tmod\t{MODULE}\t{self.installed}\th1:x=\n",
                "",
            )
        if cmd[:2] == ["go", "install"]:
            if not self.stuck:
                self.installed = cmd[2].split("@")[1]
            return 0, "", ""
        raise AssertionError(f"unexpected {cmd}")

    def fetch(self, url):
        return {"Version": self.latest, "Time": OLD}


class GoApply(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def env(self, host):
        host.bin_dir = str(self.root / "gobin")
        Path(host.bin_dir).mkdir(exist_ok=True)
        Path(host.bin_dir, "blogwatcher").write_text("x", encoding="utf-8")
        catalog = load(
            self.root / "catalog",
            {"go": [{"name": NAME}]},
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
        request = {"kind": "upgrade", "targets": [f"go:{NAME}"], "packages": []}
        built = plan.build(env, request)
        path = plan.write(env, built)
        result = applying.run(env, str(path), built["digest"], "host-supply-chain", frozenset(), "")
        return env, result

    def test_go_apply_installs_and_verifies_the_binary(self):
        host = GoHost()
        _, result = self.apply(host)
        self.assertEqual(result["status"], "ok", result)
        (action,) = result["actions"]
        self.assertEqual(action["runs"][0]["command"], ["go", "install", f"{NAME}@v0.1.0"])
        self.assertEqual(action["verify"], {"ok": True, "detail": f"{NAME} v0.1.0"})
        self.assertEqual(host.installed, "v0.1.0")

    def test_a_binary_that_still_records_the_old_version_fails_verify(self):
        host = GoHost(stuck=True)
        _, result = self.apply(host)
        self.assertEqual(result["status"], "verify_failed")
        detail = result["actions"][0]["verify"]["detail"]
        self.assertIn("v0.0.4, wanted v0.1.0", detail)

    def test_go_rollback_plan_and_apply(self):
        host = GoHost()
        env, applied = self.apply(host)
        self.assertEqual(applied["status"], "ok")
        rollback = plan.build(env, {"kind": "rollback", "receipt": applied["id"]})
        (action,) = rollback["actions"]
        self.assertEqual(action["commands"], [["go", "install", f"{NAME}@v0.0.4"]])
        path = plan.write(env, rollback)
        back = applying.run(
            env, str(path), rollback["digest"], "host-supply-chain", frozenset(), ""
        )
        self.assertEqual(back["status"], "ok", back)
        self.assertEqual(host.installed, "v0.0.4")


if __name__ == "__main__":
    unittest.main()
