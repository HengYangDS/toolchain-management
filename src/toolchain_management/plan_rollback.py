"""Rollback planners for `toolchain plan rollback`: reverse the actions a receipt ran."""

import json
import tomllib
from pathlib import Path

from toolchain_management.channels import go, homebrew, mise, npm, pnpm, uv
from toolchain_management.plan import Env, PlanError, sha
from toolchain_management.requirements import normalize_name, requirement_text

NO_ROLLBACK = {
    "cask": "Homebrew keeps no previous copy of a cask's app bundle",
    "mas": "the App Store keeps no previous version",
}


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
    if channel == "pnpm":
        return _pnpm_rollback(env, item, work, key, observations)
    if channel == "go":
        return _go_rollback(env, item, key, observations)
    if channel in NO_ROLLBACK:
        raise PlanError(f"no rollback offered for {key}: {NO_ROLLBACK[channel]}")
    if channel == "formula":
        return _homebrew_rollback(item, key)
    raise PlanError(f"no rollback for channel {channel!r}")


def _homebrew_rollback(item: dict, key: str) -> dict:
    name = item["name"]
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
    try:
        saved = tomllib.loads(saved_text)
    except ValueError as error:
        raise PlanError(f"the saved uv-receipt.toml of {name} cannot be read: {error}") from error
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
    if dropped := uv.dropped_python(tool):
        extra.append(
            f"the saved receipt's python {dropped} is not an executable file; "
            "uv chooses its default interpreter"
        )
    if not tool.get("constraints"):
        extra.append(
            "the saved receipt has no constraints; replay resolves the newest versions of "
            "whatever its requirement does not pin"
        )
    if uv.receipt_python(tool):
        verify = {
            "installed": item.get("from"),
            "receipt_sha256": sha(saved_text),
            "freeze_sha256": sha(saved_freeze),
            "name": name,
            "folder": str(tools_folder),
        }
    else:
        # Without the recorded python uv writes its own choice into the receipt, so compare the
        # requirement and the pins instead of the receipt bytes.
        main = next(
            (
                r
                for r in tool.get("requirements", [])
                if normalize_name(r.get("name", "")) == normalize_name(name)
            ),
            None,
        )
        verify = {
            "installed": item.get("from"),
            "requirement": requirement_text(main) if main else None,
            "pins_sha256": sha("\n".join(saved_freeze.splitlines())),
            "name": name,
            "folder": str(tools_folder),
        }
    return {
        "channel": "uv",
        "kind": "rollback",
        "key": key,
        "name": name,
        "from": item.get("to"),
        "to": item.get("from"),
        "commands": [uv.replay_command(tool, options, constraints, overrides, name)],
        "verify": verify,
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
        "env": npm.install_env(name),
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
        "commands": mise.upgrade_commands(
            name, wanted, str(current.get("requested_version") or ""), config, env.run
        ),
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


def _pnpm_rollback(env: Env, item: dict, work: Path, key: str, observations: dict) -> dict:
    name = item["name"]
    listing = pnpm.listing(env.run)
    current = listing.get(name) or {}
    bin_folder = pnpm.bin_dir(env.run)
    observations["pnpm"] = {
        "bin_dir": bin_folder,
        "installed": {n: entry["version"] for n, entry in listing.items()},
    }
    entry = next((e for e in env.catalog.entries("pnpm") if e["name"] == name), None)
    service = (entry or {}).get("service") or {}
    previous = str(item.get("from"))
    work.mkdir(parents=True, exist_ok=True)
    commands = [pnpm.upgrade_command(str(work), name, previous)]
    verify: dict = {"installed": previous, "name": name}
    notes: list[str] = []
    if service:
        enabled = pnpm.service_enabled(env.run, service["label"])
        observations["pnpm"]["services"] = {name: enabled}
        if enabled:
            commands.append(pnpm.restart_command(service["label"]))
            verify["health"] = service["health"]
            verify["version_field"] = service["version_field"]
        else:
            notes.append(
                f"the LaunchAgent {service['label']} is disabled; the rollback does not restart it"
            )
        backup = service.get("backup")
        if backup:
            file = _receipt_backup_file(item, backup)
            if file:
                notes.append(
                    f"restore the database backup {file} by hand only if the upgrade ran "
                    "migrations; restoring it discards data written since the backup"
                )
            else:
                notes.append(
                    "the receipt records no backup file; if the upgrade ran migrations, restore "
                    "the database backup by hand, because restoring it discards data written "
                    "since the backup"
                )
    return {
        "channel": "pnpm",
        "kind": "rollback",
        "key": key,
        "name": name,
        "from": item.get("to"),
        "to": previous,
        "commands": commands,
        "verify": verify,
        "in_use_paths": pnpm.tool_paths(bin_folder, str(current.get("path") or ""), name),
        "before": {"files": {}, "state": {"installed": item.get("to")}},
        "notes": notes,
    }


def _receipt_backup_file(item: dict, backup: dict) -> str | None:
    """The backup file the receipt's backup run reported, when its output names one."""
    field = backup.get("file_field")
    if not field:
        return None
    wanted = [str(Path(part).expanduser()) for part in backup["command"]]
    for run in item.get("runs") or []:
        if list(run.get("command") or []) == wanted:
            return pnpm.reported(str(run.get("stdout") or ""), field)
    return None


def _go_rollback(env: Env, item: dict, key: str, observations: dict) -> dict:
    name = item["name"]
    folder = go.bin_dir(env.run)
    path = go.binary(folder, name)
    recorded = go.version(env.run, path) if path and Path(path).is_file() else None
    observations["go"] = {
        "bin_dir": folder,
        "installed": {name: recorded[1] if recorded else None},
    }
    return {
        "channel": "go",
        "kind": "rollback",
        "key": key,
        "name": name,
        "from": item.get("to"),
        "to": item.get("from"),
        "commands": [go.install_command(name, str(item.get("from")))],
        "verify": {"installed": item.get("from"), "name": name, "binary": path},
        "in_use_paths": [path] if path else [],
        "before": {"files": {}, "state": {"installed": item.get("to")}},
        "notes": [],
    }
