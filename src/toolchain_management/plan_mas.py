"""App Store upgrade planner for `toolchain plan`: observations and actions for mas."""

from toolchain_management.channels import mas
from toolchain_management.plan import Env, PlanError


def _plan_mas(env: Env, names: list[str] | None, observations: dict, actions: list[dict]) -> None:
    entries = {e["name"]: e for e in env.catalog.entries("mas")}
    if names is None:
        names = sorted(entries)
    try:
        enabled = mas.spotlight(env.run)
    except Exception as error:  # noqa: BLE001 -- an unread state is not assumed enabled
        raise PlanError(f"mas: {error}") from error
    if not enabled:
        raise PlanError(
            "mas: Spotlight indexing is off (mdutil -s /); the mas lists would be empty"
        )
    installed = mas.installed(env.run)
    pending = mas.outdated(env.run)
    observations["mas"] = {
        "installed": {app_id: r.get("version") for app_id, r in sorted(installed.items())},
        "outdated": {app_id: r.get("newVersion") for app_id, r in sorted(pending.items())},
        "spotlight": enabled,
    }
    seen: set[str] = set()
    for raw in names:
        if raw in seen:
            continue
        seen.add(raw)
        entry = entries.get(raw)
        if entry is None:
            raise PlanError(f"mas:{raw} is not declared in the catalog")
        app_id = str(entry["id"])
        current = installed.get(app_id)
        if current is None:
            raise PlanError(f"mas:{raw} is declared but not installed")
        update = pending.get(app_id)
        if update is None:
            continue
        frm = str(update.get("version") or current.get("version"))
        target = str(update.get("newVersion") or "")
        if not target:
            raise PlanError(f"mas:{raw}: the outdated list names no new version")
        if target == frm:
            continue
        path = str(current.get("path") or "")
        if not path:
            raise PlanError(f"mas:{raw}: the installed list names no app path")
        actions.append(
            {
                "channel": "mas",
                "kind": "upgrade",
                "key": f"mas:{raw}",
                "name": raw,
                "from": frm,
                "to": target,
                "published": None,
                "advisories": [],
                "exempt": True,
                "closure": [{"name": raw, "from": frm, "to": target}],
                "commands": [mas.upgrade_command(app_id)],
                "verify": {"installed": target, "name": raw, "path": path},
                "app_bundles": [mas.bundle(path)],
                "in_use_paths": [],
                "before": {"files": {}, "state": {"installed": frm, "id": app_id, "path": path}},
                "notes": [
                    "the App Store names no publish time; the release age does not apply",
                    "the App Store keeps no previous version; no rollback is offered",
                ],
            }
        )
