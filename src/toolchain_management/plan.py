"""`toolchain plan`: observe the channels a request touches and build actions and a digest.

Nothing here changes host software. A plan writes its JSON under `<state_dir>/plans/` with a
digest over the catalog's bytes, the observations and the actions, so apply can refuse when the
host no longer matches what the owner said yes to.
"""

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from toolchain_management.catalog import Catalog, Policy
from toolchain_management.process import Fetcher, Poster, Runner
from toolchain_management.requirements import normalize_name, resolve

SUPPORTED = ("uv", "npm", "mise", "pnpm", "go", "mas", "formula", "cask")
COMPILE_TIMEOUT = 600
NOTHING_LISTED = "the channel lists no newer version"
MAY_HIDE = {
    **dict.fromkeys(("uv", "npm"), "; it hides any that is still inside the release age"),
    "mise": "; it hides any that is still inside the release age, unless the tool is exempt",
    "cask": "; Homebrew may leave out an app that updates itself",
}


class PlanError(RuntimeError):
    """A request the product refuses to plan."""


@dataclass(frozen=True)
class Env:
    catalog: Catalog
    state_dir: Path
    run: Runner
    fetch: Fetcher
    post: Poster
    gh: Callable[[str], object]
    now: datetime
    age_hours: int


def state_dir(policy: Policy) -> Path:
    if not policy.state_dir:
        raise PlanError("policy.toml: execution.state_dir is required to plan and apply")
    return resolve(policy.state_dir, Path.cwd())


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def digest(parts: dict) -> str:
    return sha(canonical(parts))


def _file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def catalog_hashes(catalog: Catalog) -> dict[str, str]:
    return {name: _file_sha(catalog.root / name) for name in ("tools.toml", "policy.toml")}


def parse_target(text: str) -> tuple[str, str]:
    channel, sep, name = text.partition(":")
    if not sep or channel not in SUPPORTED or not name:
        raise PlanError(
            f"target {text!r} must be <channel>:<name>, channel one of {', '.join(SUPPORTED)}"
        )
    return channel, name


def _unanswered(targets: list[str], answered: list[str]) -> dict[str, str]:
    """A reason for each named target that has neither an action nor a reason of its planner."""

    def same(text: str) -> str:
        # A uv action carries the installed spelling of the name, not the request's.
        return normalize_name(text) if text.startswith("uv:") else text

    known = {same(key) for key in answered}
    return {
        text: NOTHING_LISTED + MAY_HIDE.get(parse_target(text)[0], "")
        for text in targets
        if same(text) not in known
    }


def work_dir(env: Env, request: dict) -> Path:
    return env.state_dir / "plans" / "work" / sha(canonical(request))[:16]


def build(env: Env, request: dict) -> dict:
    """Observe and plan one request; return the plan without its timestamps."""
    work = work_dir(env, request)
    observations: dict = {}
    actions: list[dict] = []
    if request["kind"] == "upgrade":
        from toolchain_management.plan_upgrade import _upgrade

        _upgrade(env, request, work, observations, actions)
    elif request["kind"] == "rollback":
        from toolchain_management.plan_rollback import _rollback

        _rollback(env, request, work, observations, actions)
    else:
        raise PlanError(f"unknown request kind {request['kind']!r}")
    # Why a tool was held stays out of the digest: nothing the plan moves rests on it.
    held = observations.pop("held", {})
    answered = [*held, *(action["key"] for action in actions)]
    held |= _unanswered(request.get("targets", []), answered)
    parts = {
        "request": request,
        "catalog": catalog_hashes(env.catalog),
        "observations": observations,
        "actions": actions,
    }
    return {**parts, "held": held, "digest": digest(parts)}


def plan_path(env: Env, digest_hex: str) -> Path:
    return env.state_dir / "plans" / f"{digest_hex}.json"


def write(env: Env, plan: dict) -> Path:
    path = plan_path(env, plan["digest"])
    path.parent.mkdir(parents=True, exist_ok=True)
    document = {"schema": 1, "created_at": env.now.isoformat(timespec="seconds"), **plan}
    path.write_text(json.dumps(document, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return path


def report(plan: dict, path: Path | None = None) -> str:
    lines = [f"Plan {plan['digest']}" + (f" at {path}" if path else "")]
    request = plan["request"]
    if request["kind"] == "rollback":
        lines.append(f"Rollback of receipt {request.get('receipt')}")
    lines.append(
        f"Request: {request['kind']} " + ", ".join(request.get("targets", []) or ["(all outdated)"])
    )
    actions = plan["actions"]
    if not actions:
        lines.append("Nothing to do.")
    for key, reason in plan["held"].items():
        lines.append(f"  held {key}: {reason}")
    for action in actions:
        line = f"  {action['kind']} {action['key']}: {action['from']} -> {action['to']}"
        if action.get("requested") and action["requested"] != action["to"]:
            line += f" (request {action['requested']})"
        if action.get("published"):
            line += f", published {action['published']}"
        lines.append(line)
        for change in action.get("closure", []):
            if change["name"] != action["name"] or action["channel"] == "uv":
                if change["name"] != action["name"]:
                    lines.append(
                        f"      moves {change['name']}: {change['from']} -> {change['to']}"
                    )
        for command in action["commands"]:
            lines.append("      command: " + " ".join(command))
        for note in action.get("notes", []):
            lines.append(f"      note: {note}")
    return "\n".join(lines)
