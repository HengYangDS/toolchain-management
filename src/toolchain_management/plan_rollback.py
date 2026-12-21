"""Rollback planners for `toolchain plan rollback`: reverse the actions a receipt ran."""

import json
import tomllib
from pathlib import Path

from toolchain_management.channels import homebrew, mise, npm, uv
from toolchain_management.plan import Env, PlanError, sha


def _rollback(env: Env, request: dict, work: Path, observations: dict, actions: list[dict]) -> None:
    receipt_id = request.get("receipt", "")
    folder = env.state_dir / "receipts" / receipt_id
    try:
        record = json.loads((folder / "receipt.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise PlanError(f"receipt {receipt_id!r} cannot be read: {error}") from error
    ran = [item for item in record.get("actions", []) if item.get("status") != "not_run"]
    if not ran:
        raise PlanError(f"receipt {receipt_id} has no action that ran")
    observations["rollback"] = {"receipt": receipt_id, "status": record.get("status")}
    for item in reversed(ran):
        action = _rollback_action(env, folder, item, work, observations)
        if action:
            actions.append(action)


def _rollback_action(
    env: Env, folder: Path, item: dict, work: Path, observations: dict
) -> dict | None:
    channel, name = item["channel"], item["name"]
    key = f"{channel}:{name}"
    if channel == "uv":
        return _uv_rollback(env, folder, item, work, key)
    if channel == "npm":
        return _npm_rollback(env, folder, item, key, observations)
    if channel == "mise":
        return _mise_rollback(env, folder, item, key)
    if channel in ("formula", "cask"):
        return _homebrew_rollback(item, key)
    raise PlanError(f"no rollback for channel {channel!r}")


def _homebrew_rollback(item: dict, key: str) -> dict:
    name = item["name"]
    if item["channel"] == "cask":
        raise PlanError(
            f"no rollback offered for {key}: Homebrew keeps no previous copy of a cask's app bundle"
        )
    state = item.get("state") or {}
    keg = state.get("keg")
    if not keg:
        raise PlanError(f"no rollback offered for {key}: the receipt records no replaced keg")
    if not Path(keg).is_dir():
        raise PlanError(
            f"no rollback offered for {key}: the replaced keg {keg} is gone; "
            "Homebrew rollback needs the kept keg"
        )
    current, previous = str(item.get("to")), str(item.get("from"))
    newer = str(Path(keg).parent / current)
    return {
        "channel": "formula",
        "kind": "rollback",
        "key": key,
        "name": name,
        "from": current,
        "to": previous,
        "commands": [homebrew.uninstall_command(name), homebrew.link_command(name)],
        "verify": {"installed": previous, "name": name, "kind": "formula"},
        "in_use_paths": [keg, newer],
        "in_use_lsof": [keg, newer],
        "before": {"files": {}, "state": {"installed": current}},
        "notes": [
            f"dependencies installed for {current} stay installed; "
            f"{previous} is linked again from {keg}"
        ],
    }


def _uv_rollback(env: Env, folder: Path, item: dict, work: Path, key: str) -> dict:
    name = item["name"]
    before = folder / "before" / "uv" / name
    saved_text = (before / "uv-receipt.toml").read_text(encoding="utf-8")
    saved_freeze = (before / "freeze.txt").read_text(encoding="utf-8")
    saved = tomllib.loads(saved_text)
    tool = saved.get("tool", {})
    options = tool.get("options", {})
    work.mkdir(parents=True, exist_ok=True)
    constraints = None
    if tool.get("constraints"):
        constraints = str(work / f"rollback-uv-{name}-constraints.txt")
        Path(constraints).write_text(
            "\n".join(uv.constraint_lines(tool["constraints"])) + "\n", encoding="utf-8"
        )
    overrides = None
    if tool.get("overrides"):
        overrides = str(work / f"rollback-uv-{name}-overrides.txt")
        Path(overrides).write_text(
            "\n".join(uv.constraint_lines(tool["overrides"])) + "\n", encoding="utf-8"
        )
    tools_folder = uv.tool_dir(env.run)
    receipt_file = uv.receipt_path(tools_folder, name)
    current_text = receipt_file.read_text(encoding="utf-8") if receipt_file.is_file() else ""
    current_freeze = uv.freeze(env.run, uv.tool_python(tools_folder, name))
    extra = []
    if not tool.get("constraints"):
        extra.append(
            "the saved receipt has no constraints; replay resolves the newest versions of "
            "whatever its requirement does not pin"
        )
    return {
        "channel": "uv",
        "kind": "rollback",
        "key": key,
        "name": name,
        "from": item.get("to"),
        "to": item.get("from"),
        "commands": [uv.replay_command(tool, options, constraints, overrides)],
        "verify": {
            "installed": item.get("from"),
            "receipt_sha256": sha(saved_text),
            "freeze_sha256": sha(saved_freeze),
            "name": name,
            "folder": str(tools_folder),
        },
        "in_use_paths": [str(tools_folder / name)],
        "before": {
            "files": {
                f"uv/{name}/uv-receipt.toml": current_text,
                f"uv/{name}/freeze.txt": "\n".join(current_freeze) + "\n",
            },
            "state": {"installed": item.get("to")},
        },
        "source_receipt": item.get("receipt", ""),
        "notes": extra,
    }


def _npm_rollback(env: Env, folder: Path, item: dict, key: str, observations: dict) -> dict:
    del folder
    name = item["name"]
    executable = npm.executable(env.catalog.entries("mise"), env.run)
    prefix = npm.prefix(executable, env.run)
    installed = npm.installed(executable, env.run)
    observations["npm"] = {"executable": executable, "prefix": prefix, "installed": installed}
    entry = next((e for e in env.catalog.entries("npm") if e["name"] == name), None)
    allow = bool(entry.get("allow_scripts")) if entry else False
    return {
        "channel": "npm",
        "kind": "rollback",
        "key": key,
        "name": name,
        "from": item.get("to"),
        "to": item.get("from"),
        "commands": [npm.management_command(executable, name, str(item.get("from")), allow)],
        "verify": {"installed": item.get("from"), "name": name},
        "in_use_paths": npm.tool_paths(prefix, name),
        "before": {"files": {}, "state": {"installed": item.get("to")}},
        "notes": [],
    }


def _mise_rollback(env: Env, folder: Path, item: dict, key: str) -> dict:
    name = item["name"]
    saved_config = (folder / "before" / "mise" / "config.toml").read_text(encoding="utf-8")
    state = item.get("state") or {}
    requested = str(state.get("requested", ""))
    if not requested:
        raise PlanError(f"receipt for {key} does not record the requested version")
    table = mise.rows(env.run)
    rows = [row for row in table.get(name, []) if row.get("installed", True)]
    current = rows[0] if rows else {}
    config = mise.global_config(env.run)
    current_config = config.read_text(encoding="utf-8") if config.is_file() else ""
    # A "latest" request would resolve the new latest again; roll back to the saved version.
    exact = requested != "latest"
    wanted = requested if exact else str(item.get("from"))
    verify = {"installed": item.get("from"), "requested": wanted, "name": name}
    notes = []
    if exact:
        verify["config_sha256"] = sha(saved_config)
    else:
        notes.append(
            f"the saved request was latest; the config entry changes from latest to {wanted}"
        )
    return {
        "channel": "mise",
        "kind": "rollback",
        "key": key,
        "name": name,
        "from": current.get("version", item.get("to")),
        "to": item.get("from"),
        "commands": [mise.use_command(name, wanted)],
        "verify": verify,
        "in_use_paths": [str(current["install_path"])] if current.get("install_path") else [],
        "before": {
            "files": {"mise/config.toml": current_config},
            "state": {
                "installed": current.get("version"),
                "requested": current.get("requested_version"),
            },
        },
        "notes": notes,
    }
