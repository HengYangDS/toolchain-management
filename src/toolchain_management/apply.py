"""`toolchain apply`: run a plan after its gates pass, verify each action and write a receipt.

It changes host software only when the plan's digest matches a fresh observation, every gate
passes, and the caller names the digest the owner was shown. It never rolls back by itself.
"""

import fnmatch
import hashlib
import json
import time
import tomllib
from datetime import UTC, datetime
from pathlib import Path

from toolchain_management import gates, plan_rollback
from toolchain_management import plan as planning
from toolchain_management.catalog import Check
from toolchain_management.channels import go, homebrew, mas, mise, npm, pnpm, uv
from toolchain_management.process import Fetcher, fetch_status
from toolchain_management.requirements import normalize_name, requirement_text

ACTION_TIMEOUT = 900
# A restarted service answers its health read a few seconds after launchctl returns.
HEALTH_WAIT = 30
HEALTH_INTERVAL = 1.0
type Env = planning.Env


class ApplyError(RuntimeError):
    """The plan cannot be applied as asked; nothing was changed."""


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _parts(plan: dict) -> dict:
    return {key: plan[key] for key in ("request", "catalog", "observations", "actions")}


def load(env: Env, ref: str) -> dict:
    """A plan from a file path, a digest or a digest prefix under `<state_dir>/plans/`."""
    path = Path(ref)
    if not path.is_file():
        folder = env.state_dir / "plans"
        exact = folder / f"{ref}.json"
        matches = [exact] if exact.is_file() else sorted(folder.glob(f"{ref}*.json"))
        if len(matches) != 1:
            raise ApplyError(f"plan {ref!r} matches {len(matches)} files under {folder}")
        path = matches[0]
    try:
        stored = json.loads(path.read_text(encoding="utf-8"))
        recomputed = planning.digest(_parts(stored))
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise ApplyError(f"plan {path} cannot be read: {error}") from error
    if recomputed != stored.get("digest"):
        raise ApplyError(f"plan {path} is altered: digest {stored.get('digest')} != {recomputed}")
    return stored


def snapshot(paths: list[str]) -> dict[str, str | None]:
    found: dict[str, str | None] = {}
    for raw in paths:
        path = Path(raw).expanduser()
        found[raw] = _sha_bytes(path.read_bytes()) if path.is_file() else None
    return found


def _sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify(env: Env, action: dict) -> tuple[bool, str]:
    """Read the host back and check what the action promised; a failed read is a failed verify."""
    try:
        return _verify(env, action)
    except Exception as error:  # noqa: BLE001 -- the commands ran; the receipt must still close
        return False, f"cannot verify: {error}"


def _verify(env: Env, action: dict) -> tuple[bool, str]:
    want = action["verify"]
    channel = action["channel"]
    if channel == "uv":
        folder = Path(want["folder"])
        version = uv.installed(env.run).get(want["name"])
        if version != want["installed"]:
            return False, f"installed {version}, wanted {want['installed']}"
        receipt = uv.receipt_path(folder, want["name"]).read_text(encoding="utf-8")
        if "receipt_sha256" in want:
            frozen = "\n".join(uv.freeze(env.run, uv.tool_python(folder, want["name"]))) + "\n"
            if _sha(receipt) != want["receipt_sha256"]:
                return False, "uv-receipt.toml is not byte-identical to the saved receipt"
            if _sha(frozen) != want["freeze_sha256"]:
                return False, "uv pip freeze is not identical to the saved freeze"
            return True, f"{want['name']} {version}, receipt and freeze byte-identical"
        frozen = uv.freeze(env.run, uv.tool_python(folder, want["name"]))
        if _sha("\n".join(frozen)) != want["pins_sha256"]:
            return False, "uv pip freeze differs from the resolved pins"
        tool = tomllib.loads(receipt).get("tool", {})
        main = next(
            (
                r
                for r in tool.get("requirements", [])
                if normalize_name(r.get("name", "")) == normalize_name(want["name"])
            ),
            None,
        )
        if main is None or requirement_text(main) != want["requirement"]:
            return False, f"receipt requirement is {main and requirement_text(main)!r}"
        return True, f"{want['name']} {version}, {len(frozen)} pins match the plan"
    if channel == "npm":
        executable = npm.executable(env.catalog.entries("mise"), env.run)
        version = npm.installed(executable, env.run).get(want["name"])
        ok = version == want["installed"]
        return ok, f"{want['name']} {version}" + ("" if ok else f", wanted {want['installed']}")
    if channel == "mise":
        rows = [r for r in mise.rows(env.run).get(want["name"], []) if r.get("installed", True)]
        row = rows[0] if rows else {}
        config = mise.global_config(env.run)
        text = config.read_text(encoding="utf-8") if config.is_file() else ""
        if row.get("version") != want["installed"]:
            return False, f"installed {row.get('version')}, wanted {want['installed']}"
        if row.get("requested_version") != want["requested"]:
            return False, f"requested {row.get('requested_version')}, wanted {want['requested']}"
        if "config_sha256" in want and _sha(text) != want["config_sha256"]:
            return False, f"{config} differs from the config before the plan"
        return True, f"{want['name']} {want['installed']} (request {want['requested']})"
    if channel == "pnpm":
        version = pnpm.installed(env.run).get(want["name"])
        if version != want["installed"]:
            return False, f"installed {version}, wanted {want['installed']}"
        detail = f"{want['name']} {version}"
        if want.get("health"):
            ok, health = _health(
                env.fetch, want["health"], want["version_field"], want["installed"]
            )
            if not ok:
                return False, health
            detail += f", {health}"
        return True, detail
    if channel == "go":
        path = want["binary"]
        recorded = go.version(env.run, path) if Path(path).is_file() else None
        version = recorded[1] if recorded else None
        ok = version == want["installed"]
        return ok, f"{want['name']} {version}" + ("" if ok else f", wanted {want['installed']}")
    if channel == "mas":
        version = mas.bundle_version(want["path"])
        ok = version == want["installed"]
        return ok, f"{want['name']} {version}" + ("" if ok else f", wanted {want['installed']}")
    if channel in ("formula", "cask"):
        version = homebrew.installed_version(channel, want["name"], env.run)
        if version != want["installed"]:
            return False, f"installed {version}, wanted {want['installed']}"
        missing = [bundle for bundle in want.get("bundles", []) if not Path(bundle).is_dir()]
        if missing:
            return False, "missing bundle(s): " + ", ".join(missing)
        detail = f"{want['name']} {version}"
        if want.get("bundles"):
            detail += f", {len(want['bundles'])} bundle(s) present"
        return True, detail
    return False, f"no verify for channel {channel!r}"


def _health(fetch: Fetcher, url: str, field: str, wanted: str) -> tuple[bool, str]:
    """Read a restarted service's health until it answers; another version fails at once."""
    deadline = time.monotonic() + HEALTH_WAIT
    while True:
        try:
            data = fetch(url)
        except Exception as error:  # noqa: BLE001 -- a service still starting refuses the read
            last = f"health read failed: {error}"
        else:
            value = data.get(field) if isinstance(data, dict) else None
            if value == wanted:
                return True, f"service reports {wanted}"
            return False, f"service reports {value}, wanted {wanted}"
        if time.monotonic() >= deadline:
            return False, last
        time.sleep(HEALTH_INTERVAL)


def _matches(pattern: str, keys: list[str]) -> bool:
    return any(fnmatch.fnmatchcase(key, pattern) for key in keys)


def _run_check(check: Check, before: dict[str, str | None]) -> dict:
    if check.kind == "http":
        try:
            status = fetch_status(check.url)
        except Exception as error:  # noqa: BLE001 -- a refused connection is a failed check
            return {"kind": "http", "url": check.url, "ok": False, "detail": str(error)}
        return {
            "kind": "http",
            "url": check.url,
            "ok": 200 <= status < 300,
            "detail": f"HTTP {status}",
        }
    after = snapshot(list(check.paths))
    changed = [path for path in check.paths if before.get(path) != after[path]]
    return {
        "kind": "unchanged",
        "paths": list(check.paths),
        "ok": not changed,
        "detail": "unchanged" if not changed else "changed: " + ", ".join(changed),
    }


def run(
    env: Env, ref: str, expect: str, actor: str, acks: frozenset[str], owner_words: str
) -> dict:
    """Check the digest and gates, then run the actions; return the receipt-shaped result."""
    stored = load(env, ref)
    digest = stored["digest"]
    if expect.lower() != digest:
        raise ApplyError(f"--expect-digest {expect} does not match the plan digest {digest}")
    fresh = planning.build(env, stored["request"])
    if fresh["digest"] != digest:
        return {
            "status": "plan_stale",
            "plan_digest": digest,
            "fresh_digest": fresh["digest"],
            "detail": "the host or catalog changed since the plan; plan again",
        }
    results = gates.evaluate(
        env.catalog,
        stored["actions"],
        actor,
        acks,
        owner_words,
        env.run,
        env.now,
        env.age_hours,
    )
    if gates.blocking(results):
        return {"status": "refused", "plan_digest": digest, "gates": results}
    started = env.now.astimezone(UTC)
    receipt_id = started.strftime("%Y%m%dT%H%M%SZ") + "-" + digest[:8]
    folder = env.state_dir / "receipts" / receipt_id
    if folder.exists():
        raise ApplyError(f"receipt folder {folder} already exists; plan again")
    folder.mkdir(parents=True)
    (folder / "plan.json").write_text(
        json.dumps(stored, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    actions = stored["actions"]
    for item in actions:
        for relative, text in item["before"]["files"].items():
            target = folder / "before" / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
    keys = [item["key"] for item in actions]
    applicable = [
        (check, snapshot(list(check.paths)) if check.kind == "unchanged" else {})
        for check in env.catalog.policy.checks
        if any(_matches(pattern, keys) for pattern in check.when)
    ]
    record: dict = {
        "schema": 1,
        "id": receipt_id,
        "plan_digest": digest,
        "request": stored["request"],
        "actor": actor,
        "acks": sorted(acks),
        "owner_words": owner_words,
        "started_at": started.isoformat(timespec="seconds"),
        "finished_at": None,
        "status": "running",
        "gates": results,
        "actions": [
            {
                "key": item["key"],
                "channel": item["channel"],
                "kind": item["kind"],
                "name": item["name"],
                "from": item.get("from"),
                "to": item.get("to"),
                "state": (item.get("before") or {}).get("state"),
                "commands": item["commands"],
                "runs": [],
                "status": "not_run",
            }
            for item in actions
        ],
        "checks": [],
        "catalog_followup": [],
    }
    _write(folder, record)
    for item, entry in zip(actions, record["actions"], strict=True):
        if record["status"] != "running":
            continue
        entry["status"] = "running"
        failed = False
        for command in item["commands"]:
            begun, mark = datetime.now(UTC), time.monotonic()
            action_env = {**gates.ACTION_ENV, **item.get("env", {})}
            code, out, err = env.run(command, ACTION_TIMEOUT, action_env)
            entry["runs"].append(
                {
                    "command": command,
                    "started_at": begun.isoformat(timespec="seconds"),
                    "seconds": round(time.monotonic() - mark, 1),
                    "exit": code,
                    "stdout": out[-8000:],
                    "stderr": err[-8000:],
                }
            )
            if code:
                failed = True
                break
        if failed:
            entry["status"] = "failed"
            record["status"] = "failed"
        else:
            ok, detail = verify(env, item)
            entry["verify"] = {"ok": ok, "detail": detail}
            entry["status"] = "ok" if ok else "verify_failed"
            if not ok:
                record["status"] = "verify_failed"
        _write(folder, record)
    record["catalog_followup"] = [
        item["catalog_followup"]
        for item, entry in zip(actions, record["actions"], strict=True)
        if item.get("catalog_followup") and entry["status"] != "not_run"
    ]
    if record["status"] == "running":
        for check, before in applicable:
            result = _run_check(check, before)
            record["checks"].append(result)
            if not result["ok"]:
                record["status"] = "check_failed"
        if record["status"] == "running":
            record["status"] = "ok"
    record["finished_at"] = datetime.now(UTC).isoformat(timespec="seconds")
    _write(folder, record)
    record["receipt_dir"] = str(folder)
    return record


def _write(folder: Path, record: dict) -> None:
    (folder / "receipt.json").write_text(
        json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )


def report(result: dict) -> str:
    status = result["status"]
    if status == "plan_stale":
        return (
            f"Refused: plan {result['plan_digest'][:12]} is stale; the host or catalog changed.\n"
            f"Fresh digest: {result['fresh_digest']}. Plan again."
        )
    if status == "refused":
        return "Refused before changing anything:\n" + "\n".join(gates.report(result["gates"]))
    lines = [f"Receipt {result['id']} at {result.get('receipt_dir', '')}: {status}"]
    for g in result.get("gates", []):
        if g["acked"] or not g["automatic"]:
            lines.append(f"  gate {g['gate']}: {g['detail']}")
    for item in result["actions"]:
        line = f"  {item['state'] or item['status']} {item['key']}: {item['from']} -> {item['to']}"
        if item.get("verify"):
            line += f" ({item['verify']['detail']})"
        else:
            last = (item.get("runs") or [{}])[-1]
            if last.get("stderr"):
                line += f" (exit {last.get('exit')}: {last['stderr'].strip()[:200]})"
        lines.append(line)
    for check in result["checks"]:
        where = check.get("url") or ", ".join(check.get("paths", []))
        lines.append(f"  check {'ok' if check['ok'] else 'FAILED'} {where}: {check['detail']}")
    for item in result.get("catalog_followup", []):
        if "version" in item:
            lines.append(
                f"  catalog follow-up: set {item['key']} version = {item['version']!r} "
                f"in {item['file']}"
            )
        else:
            spec = "none" if item["spec"] is None else repr(item["spec"])
            lines.append(
                f"  catalog follow-up: set {item['key']} spec = {spec}, with = "
                f"{item['with']!r} in {item['file']}"
            )
    if result.get("checks") and any(not c["ok"] for c in result["checks"]):
        lines.append(
            "A check failed after the actions ran. Apply never rolls back by itself; "
            + _undo(result)
            + " Or keep the change and fix the check."
        )
    if status in ("failed", "verify_failed"):
        lines.append(f"Apply stopped at the first failure. {_undo(result)}")
    return "\n".join(lines)


def _undo(result: dict) -> str:
    ran = [item for item in result["actions"] if item["status"] != "not_run"]
    # A channel added to NO_ROLLBACK needs its own line of wording below.
    rollbackable = [item for item in ran if item.get("channel") not in plan_rollback.NO_ROLLBACK]
    casks = [item for item in ran if item.get("channel") == "cask"]
    apps = [item for item in ran if item.get("channel") == "mas"]
    parts = []
    if rollbackable:
        kegs = [
            f"{item['key']} ({item['state']['keg']})"
            for item in rollbackable
            if item.get("channel") == "formula" and (item.get("state") or {}).get("keg")
        ]
        text = f"Plan rollback {result['id']} to undo."
        if kegs:
            text += " Formula rollback needs the replaced keg: " + ", ".join(kegs) + "."
        parts.append(text)
    if casks:
        parts.append(
            "Homebrew cask rollback is not offered on this host; reinstall the cask to undo."
        )
    if apps:
        parts.append("App Store apps keep no previous version; no rollback is offered for them.")
    return " ".join(parts) or "Nothing ran."
