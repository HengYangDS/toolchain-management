"""Shared fixtures for the plan tests: a frozen clock and an Env over fake runners."""

import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path

from support import load, toml_value

from toolchain_management import plan

NOW = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)
OLD = "2026-12-01T00:00:00Z"
YOUNG = "2026-12-19T08:00:00Z"
PREFLIGHT = {
    "max_swap_used_gib": 32,
    "memory_pressure_level": 1,
    "host_admission_dir": "/tmp/admission",
    "proof_bound_tools": [],
    "coordinate": [],
}


def fake_run(replies, writes=None):
    writes = writes or {}

    def run(cmd, timeout, env=None):
        for prefix, writer in writes.items():
            if tuple(cmd[: len(prefix)]) == prefix:
                return writer(cmd)
        for prefix, reply in replies.items():
            if tuple(cmd[: len(prefix)]) == prefix:
                return reply
        raise AssertionError(f"unexpected command {cmd}")

    return run


def env_for(
    root: Path, tools, policy_extra=None, replies=None, writes=None, post=None, gh=None, fetch=None
):
    policy = {
        "age": {"source": "mise:minimum_release_age", "advisories": ["osv"]},
        "execution": {"actors": ["host-supply-chain"], "state_dir": str(root / "state")},
        "preflight": PREFLIGHT,
    }
    policy.update(policy_extra or {})
    catalog = load(root / "catalog", tools, policy)
    return plan.Env(
        catalog=catalog,
        state_dir=root / "state",
        run=fake_run(replies or {}, writes),
        fetch=fetch or (lambda url: {"urls": [{"upload_time_iso_8601": OLD}]}),
        post=post or (lambda url, payload: {"vulns": []}),
        gh=gh or (lambda path: []),
        now=NOW,
        age_hours=24,
    )


class UvCase(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.tools_dir = self.root / "tools"
        self.receipt = self.tools_dir / "alpha" / "uv-receipt.toml"
        self.receipt.parent.mkdir(parents=True)
        self.receipt.write_text(
            "[tool]\nrequirements = "
            + toml_value([{"name": "alpha", "extras": ["mcp"], "specifier": "<2"}])
            + '\npython = "/usr/bin/python3"\n[tool.options]\n'
            + 'exclude-newer-span = "PT24H"\nlink-mode = "clone"\n',
            encoding="utf-8",
        )
        self.replies = {
            ("uv", "tool", "dir"): (0, str(self.tools_dir) + "\n", ""),
            ("uv", "tool", "list", "--outdated"): (0, "alpha v1.0.0 [latest: 2.0.0]\n", ""),
            ("uv", "tool", "list"): (0, "alpha v1.0.0\n", ""),
            ("uv", "pip", "freeze"): (0, "beta==1.0.0\nalpha==1.0.0\n", ""),
        }
        self.writes = {("uv", "pip", "compile"): self.compile}

    commands: list[list[str]] = []

    def compile(self, cmd):
        self.commands.append(list(cmd))
        pins = Path(cmd[cmd.index("-o") + 1])
        pins.write_text("# via alpha\nbeta==1.0.0\nalpha==2.0.0\n", encoding="utf-8")
        return 0, "", ""

    def compile_pins(self, version):
        def compile_to(cmd):
            self.commands.append(list(cmd))
            Path(cmd[cmd.index("-o") + 1]).write_text(
                f"# via alpha\nbeta==1.0.0\nalpha=={version}\n", encoding="utf-8"
            )
            return 0, "", ""

        return {("uv", "pip", "compile"): compile_to}
