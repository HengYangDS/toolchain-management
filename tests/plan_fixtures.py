"""Shared fixtures for the plan tests: a frozen clock and an Env over fake runners."""

from datetime import UTC, datetime
from pathlib import Path

from support import load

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
