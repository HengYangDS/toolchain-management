"""Homebrew planners for `toolchain plan`: one action per outdated formula or cask."""

from toolchain_management.channels import homebrew, short
from toolchain_management.plan import Env, PlanError
from toolchain_management.plan_upgrade import _notes, _publish

FORMULA_ROLLBACK_NOTE = (
    "rollback offered while the replaced keg stays in the Cellar; brew cleanup removes it"
)
CASK_ROLLBACK_NOTE = "no rollback offered: Homebrew keeps no previous copy of a cask's app bundle"


def _plan_homebrew(
    env: Env,
    kind: str,
    names: list[str] | None,
    observations: dict,
    actions: list[dict],
    records: dict[str, list[dict]],
) -> None:
    entries = {entry["name"]: entry for entry in env.catalog.entries(kind)}
    records = records[kind]
    if kind == "formula":
        # brew upgrade also moves outdated dependents and dependencies, which no action names.
        observations["formula"] = {"outdated": [record["name"] for record in records]}
    by_name: dict[str, dict] = {}
    for record in records:
        by_name.setdefault(record["name"], record)
        by_name.setdefault(short(record["name"]), record)
    explicit = names is not None
    if names is None:
        names = sorted(name for name in entries if name in by_name or short(name) in by_name)
    cellar = homebrew.cellar(env.run) if kind == "formula" else ""
    seen: set[str] = set()
    for raw in names:
        if raw in seen:
            continue
        seen.add(raw)
        entry = entries.get(raw)
        if entry is None:
            raise PlanError(f"{kind}:{raw} is not declared in the catalog")
        record = by_name.get(raw) or by_name.get(short(raw))
        if not record:
            if explicit:
                found = homebrew.info(env.run, kind, raw)
                if found.get("pinned"):
                    pin = found.get("pinned_version") or found["installed_versions"][-1]
                    raise PlanError(f"{kind}:{raw} is pinned in Homebrew at {pin}; unpin it first")
                if not found.get("installed"):
                    raise PlanError(f"{kind}:{raw} is declared but not installed")
            continue
        installed = record["installed_versions"][-1]
        if record.get("pinned"):
            pin = record.get("pinned_version") or installed
            if explicit:
                raise PlanError(f"{kind}:{raw} is pinned in Homebrew at {pin}; unpin it first")
            continue
        target = record.get("current_version")
        if not target or target == installed:
            continue
        published, publish_note = _publish(
            lambda *_, name=raw: homebrew.publish_time(env.run, env.gh, kind, name), env.fetch
        )
        command = homebrew.upgrade_command(kind, raw)
        verify: dict = {"installed": target, "name": raw, "kind": kind}
        state: dict = {"installed": installed}
        in_use_paths: list[str] = []
        in_use_lsof: list[str] = []
        app_bundles: list[str] = []
        if kind == "formula":
            kegs = [homebrew.keg(cellar, raw, version) for version in record["installed_versions"]]
            state["keg"] = kegs[-1]
            in_use_paths = kegs
            in_use_lsof = kegs
            rollback = {"offered": True, "note": FORMULA_ROLLBACK_NOTE}
        else:
            record_info = homebrew.info(env.run, "cask", raw)
            app_bundles = sorted(
                set(homebrew.app_bundles(record_info.get("artifacts", [])))
                | set(entry.get("apps", []))
            )
            verify["bundles"] = app_bundles
            state["bundles"] = app_bundles
            rollback = {"offered": False, "note": CASK_ROLLBACK_NOTE}
        actions.append(
            {
                "channel": kind,
                "kind": "upgrade",
                "key": f"{kind}:{raw}",
                "name": raw,
                "from": installed,
                "to": target,
                "published": published,
                "advisories": [],
                "exempt": False,
                "closure": [{"name": raw, "from": installed, "to": target}],
                "commands": [command],
                "verify": verify,
                "in_use_paths": in_use_paths,
                "in_use_lsof": in_use_lsof,
                "app_bundles": app_bundles,
                "rollback": rollback,
                "before": {"files": {}, "state": state},
                "notes": _notes(publish_note, None, [rollback["note"]]),
            }
        )
