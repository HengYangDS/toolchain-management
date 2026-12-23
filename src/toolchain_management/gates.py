"""The gates a batch passes before it changes host software; see the plan contract."""

import json
import re
from datetime import datetime, timedelta
from pathlib import Path

from toolchain_management.catalog import Catalog, Policy
from toolchain_management.process import Runner
from toolchain_management.requirements import resolve

ACKABLE = ("age", "in-use", "proof-bound", "coordinate")
# Native settings that keep the package managers from asking questions; stdin is closed anyway.
ACTION_ENV = {
    "UV_NO_PROGRESS": "1",
    "CI": "1",
    "npm_config_update_notifier": "false",
    "HOMEBREW_NO_AUTO_UPDATE": "1",
    "HOMEBREW_NO_ENV_HINTS": "1",
    "HOMEBREW_NO_INSTALL_CLEANUP": "1",
}
_UNITS = {"K": 2**-20, "M": 2**-10, "G": 1.0, "T": 2**10}


def parse_swap(text: str) -> tuple[float, float]:
    """The swap total and used, in GiB, from `sysctl vm.swapusage`."""
    match = re.search(r"total = ([\d.]+)([KMGT])\s+used = ([\d.]+)([KMGT])", text)
    if not match:
        raise ValueError(f"cannot read swap usage from {text.strip()!r}")
    return float(match[1]) * _UNITS[match[2]], float(match[3]) * _UNITS[match[4]]


def memory(policy: Policy, run: Runner) -> tuple[bool, str]:
    """Host admission rule 9: swap used below its limit and memory pressure normal."""
    preflight = policy.preflight
    assert preflight is not None
    code, out, err = run(["sysctl", "vm.swapusage"], 30, None)
    if code:
        return False, f"cannot read swap usage: {err.strip() or code}"
    try:
        total, used = parse_swap(out)
    except ValueError as error:
        return False, str(error)
    code, out, err = run(["sysctl", "kern.memorystatus_vm_pressure_level"], 30, None)
    if code:
        return False, f"cannot read memory pressure: {err.strip() or code}"
    try:
        level = int(out.strip().rsplit(" ", 1)[-1])
    except ValueError:
        return False, f"cannot read memory pressure from {out.strip()!r}"
    limit = preflight.max_swap_used_gib
    ok = used < limit and level == preflight.memory_pressure_level
    detail = (
        f"swap used {used:.2f} GiB of {total:.2f} (limit {limit:g}), pressure {level} "
        f"(needs {preflight.memory_pressure_level})"
    )
    return ok, detail


def tickets(directory: Path) -> list[dict]:
    """The host-admission tickets queued or running now."""
    if not directory.is_dir():
        return []
    found = []
    for path in sorted(directory.glob("*.json")):
        try:
            item = json.loads(path.read_text(encoding="utf-8"))
        except OSError, ValueError:
            item = None
        found.append(item if isinstance(item, dict) else {"file": path.name})
    return found


def in_use(paths: list[str], run: Runner) -> tuple[list[int], str | None]:
    """Pids whose command line contains one of the paths; None error when the probe fails."""
    pids: set[int] = set()
    for path in paths:
        code, out, err = run(["pgrep", "-f", re.escape(path)], 30, None)
        if code == 0:
            pids.update(int(part) for part in out.split() if part.isdigit())
        elif code != 1:
            return [], f"pgrep failed for {path}: {err.strip() or code}"
    return sorted(pids), None


def lsof_loaded(
    paths: list[str], run: Runner, program_only: bool = False
) -> tuple[list[tuple[int, str]], str | None]:
    """(pid, path) pairs of processes whose loaded text file lies under one of the paths.

    With program_only, only the process's own program counts, which lsof lists first.
    """
    if not paths:
        return [], None
    # Another locale would escape a name such as 文心.
    code, out, err = run(["lsof", "-nP", "-d", "txt"], 60, {"LC_ALL": "en_US.UTF-8"})
    if code not in (0, 1) or (code == 1 and err.strip()):
        return [], f"lsof failed: {err.strip() or code}"
    roots = [path.rstrip("/") + "/" for path in paths]
    found = []
    seen: set[str] = set()
    for line in out.splitlines():
        parts = line.split(None, 8)
        if len(parts) < 9 or not parts[1].isdigit():
            continue
        if program_only and parts[1] in seen:
            continue
        seen.add(parts[1])
        name = parts[8].strip()
        root = next((r for r in roots if name.startswith(r)), None)
        if root:
            found.append((int(parts[1]), root[:-1]))
    return found, None


def age_ok(action: dict, now: datetime, age_hours: int) -> bool | None:
    published = action.get("published")
    if not published:
        return None
    return now - datetime.fromisoformat(published) >= timedelta(hours=age_hours)


def _entry(catalog: Catalog, action: dict) -> dict | None:
    return next(
        (e for e in catalog.entries(action["channel"]) if e["name"] == action["name"]), None
    )


def _result(gate: str, ok: bool, automatic: bool, detail: str, acked: bool = False) -> dict:
    return {"gate": gate, "ok": ok, "automatic": automatic, "acked": acked, "detail": detail}


def evaluate(
    catalog: Catalog,
    actions: list[dict],
    actor: str,
    acks: frozenset[str],
    owner_words: str,
    run: Runner,
    now: datetime,
    age_hours: int,
) -> list[dict]:
    """Every gate's result for one batch, in a fixed order."""
    policy = catalog.policy
    upgrades = [a for a in actions if a["kind"] == "upgrade"]
    return [
        _actor(policy, actor),
        _memory_gate(policy, run),
        _holds(catalog, upgrades),
        _follows(catalog, actions, upgrades),
        _age(upgrades, now, age_hours, acks, owner_words),
        _in_use(actions, acks, run),
        _app_running(actions, run),
        _proof_bound(policy, upgrades, acks),
        _coordinate(policy, upgrades, acks),
    ]


def blocking(results: list[dict]) -> list[str]:
    return [r["gate"] for r in results if not r["ok"]]


def _actor(policy: Policy, actor: str) -> dict:
    ok = actor in policy.actors
    detail = f"{actor} is a declared actor" if ok else f"{actor} is not in execution.actors"
    return _result("actor", ok, True, detail)


def _memory_gate(policy: Policy, run: Runner) -> dict:
    if policy.preflight is None:
        return _result("memory", False, True, "policy.toml declares no preflight")
    ok, detail = memory(policy, run)
    return _result("memory", ok, True, detail)


def _holds(catalog: Catalog, upgrades: list[dict]) -> dict:
    held = []
    for action in upgrades:
        entry = _entry(catalog, action)
        if entry and entry.get("hold"):
            held.append(f"{action['key']}: {entry['hold']}")
    if held:
        return _result("hold", False, True, "; ".join(held))
    return _result("hold", True, True, "no planned upgrade is held")


def _follows(catalog: Catalog, actions: list[dict], upgrades: list[dict]) -> dict:
    keys = {a["key"] for a in actions}
    missing = []
    for action in upgrades:
        entry = _entry(catalog, action)
        if entry and entry.get("follows") and entry["follows"] not in keys:
            missing.append(f"{action['key']} follows {entry['follows']}, which does not move")
    if missing:
        return _result("follows", False, True, "; ".join(missing))
    return _result("follows", True, True, "no follower moves alone")


def _age(
    upgrades: list[dict], now: datetime, age_hours: int, acks: frozenset[str], owner_words: str
) -> dict:
    waiting = []
    for action in upgrades:
        stated = age_ok(action, now, age_hours)
        if stated is True:
            continue
        if action.get("exempt"):
            continue
        if action.get("advisories"):
            continue
        if "age" not in acks or not owner_words.strip():
            published = action.get("published") or "unknown publish time"
            waiting.append(f"{action['key']} {action['to']} ({published})")
    if not waiting:
        acked = "age" in acks and bool(owner_words.strip()) and bool(upgrades)
        detail = "every target passes the age, is exempt or names an advisory"
        if acked:
            detail += f"; age acknowledged with owner words: {owner_words}"
        return _result("age", True, False, detail, acked=acked)
    if "age" in acks and not owner_words.strip():
        return _result("age", False, False, "--ack age needs --owner-words")
    detail = f"inside the {age_hours} h release age: " + "; ".join(waiting)
    if "age" in acks:
        detail += "; --ack age needs --owner-words, not a bare acknowledgement"
    return _result("age", False, False, detail)


def _in_use(actions: list[dict], acks: frozenset[str], run: Runner) -> dict:
    found: dict[int, str] = {}
    owners: dict[str, str] = {}
    for action in actions:
        pids, error = in_use(action.get("in_use_paths", []), run)
        if error:
            return _result("in-use", False, False, error)
        for pid in pids:
            found.setdefault(pid, action["key"])
        for path in action.get("in_use_lsof", []):
            owners.setdefault(path.rstrip("/"), action["key"])
    if owners:
        loaded, error = lsof_loaded(list(owners), run)
        if error:
            return _result("in-use", False, False, error)
        for pid, path in loaded:
            found.setdefault(pid, owners[path])
    if not found:
        return _result("in-use", True, False, "no process runs from what the batch replaces")
    listed = ", ".join(f"pid {pid} ({key})" for pid, key in sorted(found.items()))
    ok = "in-use" in acks
    return _result("in-use", ok, False, f"in use: {listed}", acked=ok)


def _app_running(actions: list[dict], run: Runner) -> dict:
    bundles = [bundle for action in actions for bundle in action.get("app_bundles", [])]
    found: dict[int, str] = {}
    for bundle in bundles:
        # The program or the script it was started with; a later argument may only name the app.
        started = "^([^ ]+ (-[^ ]+ )*)?" + re.escape(bundle + "/Contents/")
        code, out, err = run(["pgrep", "-a", "-f", started], 30, None)
        if code == 0:
            for part in out.split():
                if part.isdigit():
                    found.setdefault(int(part), bundle)
        elif code != 1:
            return _result(
                "app-running", False, True, f"pgrep failed for {bundle}: {err.strip() or code}"
            )
    # Only the program: the notification services keep files of apps that are closed loaded.
    loaded, error = lsof_loaded(bundles, run, program_only=True)
    if error:
        return _result("app-running", False, True, error)
    for pid, bundle in loaded:
        found.setdefault(pid, bundle)
    if not found:
        return _result("app-running", True, True, "no cask app is running")
    listed = ", ".join(f"pid {pid} ({bundle})" for pid, bundle in sorted(found.items()))
    return _result("app-running", False, True, f"running: {listed}")


def _proof_bound(policy: Policy, actions: list[dict], acks: frozenset[str]) -> dict:
    if policy.preflight is None:
        return _result("proof-bound", False, False, "policy.toml declares no preflight")
    bound = [
        (a["key"], a["key"]) for a in actions if a["key"] in policy.preflight.proof_bound_tools
    ]
    if not bound:
        return _result("proof-bound", True, False, "no proof-bound tool moves")
    directory = resolve(policy.preflight.host_admission_dir, Path.cwd())
    running = tickets(directory)
    if not running:
        return _result("proof-bound", True, False, "no host-admission ticket is running")
    owners = ", ".join(str(t.get("owner") or t.get("file") or "unknown") for t in running)
    ok = "proof-bound" in acks
    return _result(
        "proof-bound",
        ok,
        False,
        f"{len(running)} host-admission ticket(s) running ({owners})",
        acked=ok,
    )


def _coordinate(policy: Policy, actions: list[dict], acks: frozenset[str]) -> dict:
    if policy.preflight is None:
        return _result("coordinate", False, False, "policy.toml declares no preflight")
    listed = [a["key"] for a in actions if a["key"] in policy.preflight.coordinate]
    if not listed:
        return _result("coordinate", True, False, "no coordinated tool moves")
    ok = "coordinate" in acks
    return _result("coordinate", ok, False, f"coordinate: {', '.join(listed)}", acked=ok)


def report(results: list[dict]) -> list[str]:
    lines = []
    for r in results:
        mark = "pass" if r["ok"] else "REFUSED"
        kind = "automatic" if r["automatic"] else ("acknowledged" if r["acked"] else "needs ack")
        lines.append(f"  [{mark}; {kind}] {r['gate']}: {r['detail']}")
    return lines
