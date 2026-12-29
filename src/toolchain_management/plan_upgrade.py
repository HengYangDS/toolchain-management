"""Upgrade planners for `toolchain plan`: uv, npm, mise, pnpm, Go and mas actions."""

import tomllib
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path

from toolchain_management import advisories
from toolchain_management.channels import go, homebrew, mise, moves_back, npm, pnpm, uv
from toolchain_management.plan import SUPPORTED, Env, PlanError, parse_target, sha
from toolchain_management.process import Fetcher
from toolchain_management.requirements import normalize_name, requirement_text


def _upgrade(env: Env, request: dict, work: Path, observations: dict, actions: list[dict]) -> None:
    targets = request.get("targets", [])
    packages = request.get("packages", [])
    wanted: dict[str, list[str] | None] = {
        channel: None if env.catalog.entries(channel) else [] for channel in SUPPORTED
    }
    if targets:
        wanted = {channel: [] for channel in SUPPORTED}
        for text in targets:
            channel, name = parse_target(text)
            wanted[channel].append(name)  # type: ignore[union-attr]
    if packages and not (targets and wanted["uv"]):
        raise PlanError("--package needs an explicit uv target")
    # None means every outdated declared tool; [] means none.
    if wanted["uv"] != []:
        _plan_uv(env, wanted["uv"], packages, work, observations, actions)
    if wanted["npm"] != []:
        _plan_npm(env, wanted["npm"], observations, actions)
    if wanted["pnpm"] != []:
        _plan_pnpm(env, wanted["pnpm"], work, observations, actions)
    if wanted["mise"] != []:
        _plan_mise(env, wanted["mise"], observations, actions)
    if wanted["go"] != []:
        _plan_go(env, wanted["go"], observations, actions)
    if wanted["mas"] != []:
        from toolchain_management.plan_mas import _plan_mas

        _plan_mas(env, wanted["mas"], actions)
    if wanted["formula"] != [] or wanted["cask"] != []:
        from toolchain_management.plan_homebrew import _plan_homebrew

        records = homebrew.outdated(env.run)
        if wanted["formula"] != []:
            _plan_homebrew(env, "formula", wanted["formula"], observations, actions, records)
        if wanted["cask"] != []:
            _plan_homebrew(env, "cask", wanted["cask"], observations, actions, records)


def _publish(
    reader: Callable[..., str], fetch: Fetcher, *args: str
) -> tuple[str | None, str | None]:
    try:
        return reader(fetch, *args), None
    except Exception as error:  # noqa: BLE001 -- an unread time leaves the age unknown, never a pass
        return None, f"publish time not read: {error}"


def _age_ok(published: str | None, now: datetime, age_hours: int) -> bool | None:
    if not published:
        return None
    return now - datetime.fromisoformat(published) >= timedelta(hours=age_hours)


def _advisories(
    env: Env, channel: str, name: str, version: str, published: str | None
) -> tuple[list[str], str | None]:
    """Advisories for a target that does not pass the age; none are queried otherwise."""
    if "osv" not in env.catalog.policy.advisories:
        return [], None
    if _age_ok(published, env.now, env.age_hours) is True:
        return [], None
    try:
        return advisories.query(channel, name, version, env.post), None
    except Exception as error:  # noqa: BLE001 -- a failed query names no advisory
        return [], f"advisory query failed: {error}"


def _notes(publish_note: str | None, advisory_note: str | None, extra: list[str]) -> list[str]:
    return [text for text in (publish_note, advisory_note, *extra) if text]


def _resolved(new_map: dict[str, str], tool: str, name: str) -> str:
    """The version `uv pip compile` for `tool` pinned `name` to."""
    line = new_map.get(name, "")
    if not line.startswith(f"{name}=="):
        raise PlanError(
            f"uv pip compile for {tool} resolved {line or 'nothing'}, not {name}==<version>"
        )
    return line.split("==", 1)[1]


def _plan_uv(
    env: Env,
    names: list[str] | None,
    packages: list[str],
    work: Path,
    observations: dict,
    actions: list[dict],
) -> None:
    entries = {normalize_name(e["name"]): e for e in env.catalog.entries("uv")}
    folder = uv.tool_dir(env.run)
    listing = uv.installed(env.run)
    window = f"{env.age_hours}h"
    outdated = uv.outdated(env.run, window)
    by_key = {normalize_name(n): (n, v) for n, v in listing.items()}
    latest_by_key = {normalize_name(n): v for n, v in outdated.items()}
    if names is None:
        names = sorted(by_key[key][0] for key in latest_by_key if key in entries)
    held: dict[str, str] = {}
    seen: set[str] = set()
    for raw in names:
        key = normalize_name(raw)
        if key in seen:
            continue
        seen.add(key)
        entry = entries.get(key)
        if entry is None:
            raise PlanError(f"uv:{raw} is not declared in the catalog")
        if entry.get("path"):
            raise PlanError(f"uv:{raw} is installed from a local path; nothing newer to plan")
        if key not in by_key:
            raise PlanError(f"uv:{raw} is declared but not installed")
        installed_name, installed = by_key[key]
        latest = latest_by_key.get(key)
        moved = bool(latest) and latest != installed
        if not moved and not packages:
            continue
        target = latest if moved else installed
        receipt_file = uv.receipt_path(folder, installed_name)
        if not receipt_file.is_file():
            raise PlanError(f"uv:{raw} has no uv-receipt.toml")
        text = receipt_file.read_text(encoding="utf-8")
        try:
            receipt = tomllib.loads(text)
        except ValueError as error:
            raise PlanError(f"uv:{raw} has an unreadable uv-receipt.toml: {error}") from error
        tool = receipt.get("tool", {})
        options = tool.get("options", {})
        python = uv.tool_python(folder, installed_name)
        frozen = uv.freeze(env.run, python)
        mapping = uv.pins_map(frozen)
        moves_with = [
            normalize_name(p) for p in entry.get("moves_with", []) if normalize_name(p) in mapping
        ]
        named = []
        for package in packages:
            pkg = normalize_name(package)
            if pkg not in mapping:
                raise PlanError(f"uv:{raw} has no package {package} in its environment")
            if pkg not in named:
                named.append(pkg)
        requirements = tool.get("requirements", [])
        main_at = next(
            (i for i, r in enumerate(requirements) if normalize_name(r.get("name", "")) == key),
            None,
        )
        if main_at is None:
            raise PlanError(f"uv:{raw} has no requirement of its own in its uv-receipt.toml")
        hold = ""
        while True:
            moving = ([key] if moved else []) + (moves_with if moved else []) + named
            texts = [requirement_text(r) for r in requirements]
            main = texts[main_at]
            if moved:
                # Unpinned, so uv resolves the newest version the release-age window allows.
                texts[main_at] = uv.main_requirement(installed_name, entry, None)
            carried = [
                i
                for i, r in enumerate(requirements)
                if i != main_at
                and normalize_name(r.get("name", "")) in moving
                and uv.exact_pin(r.get("specifier"))
            ]
            for i in carried:
                # -P only relaxes pins from the previous output; an exact input pin must go too.
                texts[i] = uv.main_requirement(requirements[i]["name"], requirements[i], None)
            pins, new_map, pins_file, overrides_file = uv.resolve_pins(
                env.run, work, installed_name, tool, texts, moving, python, frozen, window
            )
            if not moved:
                if new_map.get(key) != f"{key}=={target}":
                    raise PlanError(
                        f"uv pip compile for {installed_name} resolved {new_map.get(key)}, "
                        f"not {key}=={target}" + (f"; the tool is held: {hold}" if hold else "")
                    )
                break
            version = _resolved(new_map, installed_name, key)
            if version != installed and not moves_back(installed, version):
                target = version
                main = uv.main_requirement(installed_name, entry, target)
                break
            hold = "uv resolves nothing newer under the release age and its other requirements"
            if not named:
                break
            # The tool is held: compile again from the receipt's own main requirement.
            moved, target = False, installed
        idle = mapping == new_map
        if idle and named:
            nothing = "uv resolves nothing newer for the named packages"
            hold = f"{hold}; {nothing}" if hold else nothing
        if hold:
            held[f"uv:{installed_name}"] = hold
        if idle or (hold and not named):
            continue
        closure = [
            {"name": n, "from": uv.version(mapping.get(n)), "to": uv.version(new_map.get(n))}
            for n in sorted(set(mapping) | set(new_map))
            if mapping.get(n) != new_map.get(n)
        ]
        published, publish_note = _publish(uv.pypi_upload_time, env.fetch, installed_name, target)
        advisory_ids, advisory_note = _advisories(env, "uv", installed_name, target, published)
        extra = []
        if not moved:
            extra.append("moves only the named packages; the tool stays at " + str(installed))
        if dropped := uv.dropped_python(tool):
            extra.append(
                f"the receipt's python {dropped} is not an executable file; "
                "uv chooses its default interpreter"
            )
        moved_pins = {}
        for i in carried:
            name = normalize_name(requirements[i]["name"])
            moved_pins[name] = uv.main_requirement(
                requirements[i]["name"], requirements[i], _resolved(new_map, installed_name, name)
            )
        followup = uv.catalog_followup(
            entry, installed_name, main, requirements, main_at, moved_pins, env.catalog.root
        )
        command = uv.upgrade_command(
            tool,
            options,
            installed_name,
            main,
            pins_file,
            overrides_file,
            window,
            moved_pins,
        )
        action = {
            "channel": "uv",
            "kind": "upgrade",
            "key": f"uv:{installed_name}",
            "name": installed_name,
            "from": installed,
            "to": target,
            "published": published,
            "advisories": advisory_ids,
            "exempt": bool(entry.get("owner_exempt")),
            "closure": closure,
            "commands": [command],
            "verify": {
                "installed": target,
                "requirement": main,
                "pins_sha256": sha("\n".join(pins)),
                "name": installed_name,
                "folder": str(folder),
            },
            "in_use_paths": [str(folder / installed_name)],
            "before": {
                "files": {
                    f"uv/{installed_name}/uv-receipt.toml": text,
                    f"uv/{installed_name}/freeze.txt": "\n".join(frozen) + "\n",
                },
                "state": {"installed": installed},
            },
            "catalog_followup": followup,
            "notes": _notes(publish_note, advisory_note, extra),
        }
        actions.append(action)
    if held:
        observations["held"] = held


def _plan_npm(env: Env, names: list[str] | None, observations: dict, actions: list[dict]) -> None:
    executable = npm.executable(env.catalog.entries("mise"), env.run)
    outdated = npm.outdated(executable, env.run, npm.NO_AGE_ENV)
    installed = npm.installed(executable, env.run)
    prefix = npm.prefix(executable, env.run)
    entries = {e["name"]: e for e in env.catalog.entries("npm")}
    observations["npm"] = {"executable": executable, "prefix": prefix}
    explicit = names is not None
    if names is None:
        names = sorted(n for n in outdated if n in entries)
    seen: set[str] = set()
    for raw in names:
        if raw in seen:
            continue
        seen.add(raw)
        entry = entries.get(raw)
        if entry is None:
            raise PlanError(f"npm:{raw} is not declared in the catalog")
        if explicit and raw not in installed:
            raise PlanError(f"npm:{raw} is declared but not installed")
        record = outdated.get(raw)
        if not record or not record.get("latest"):
            continue
        target = str(record["latest"])
        frm = record.get("current") or installed.get(raw)
        if not frm or frm == target:
            continue
        published, publish_note = _publish(npm.publish_time, env.fetch, raw, target)
        advisory_ids, advisory_note = _advisories(env, "npm", raw, target, published)
        actions.append(
            {
                "channel": "npm",
                "kind": "upgrade",
                "key": f"npm:{raw}",
                "name": raw,
                "from": frm,
                "to": target,
                "published": published,
                "advisories": advisory_ids,
                "exempt": bool(entry.get("owner_exempt")),
                "closure": [{"name": raw, "from": frm, "to": target}],
                "commands": [
                    npm.management_command(
                        executable, raw, target, bool(entry.get("allow_scripts"))
                    )
                ],
                "env": npm.install_env(raw),
                "verify": {"installed": target, "name": raw},
                "in_use_paths": npm.tool_paths(prefix, raw),
                "before": {"files": {}, "state": {"installed": frm}},
                "notes": _notes(publish_note, advisory_note, []),
            }
        )


def _plan_pnpm(
    env: Env, names: list[str] | None, work: Path, observations: dict, actions: list[dict]
) -> None:
    entries = {e["name"]: e for e in env.catalog.entries("pnpm")}
    listing = pnpm.listing(env.run)
    bin_folder = pnpm.bin_dir(env.run)
    observations["pnpm"] = {"bin_dir": bin_folder}
    services: dict[str, bool] = {}
    if names is None:
        names = sorted(entries)
    seen: set[str] = set()
    for raw in names:
        if raw in seen:
            continue
        seen.add(raw)
        entry = entries.get(raw)
        if entry is None:
            raise PlanError(f"pnpm:{raw} is not declared in the catalog")
        current = listing.get(raw)
        if current is None:
            raise PlanError(f"pnpm:{raw} is declared but not installed")
        installed = current["version"]
        try:
            target, published = pnpm.stable(env.fetch, raw)
        except Exception as error:  # noqa: BLE001 -- an unread registry refuses the plan
            raise PlanError(f"pnpm:{raw}: the registry could not be read: {error}") from error
        if target == installed or moves_back(installed, target):
            continue
        publish_note = None
        if not published:
            publish_note = f"publish time not read: the registry lists no time for {target}"
        advisory_ids, advisory_note = _advisories(env, "npm", raw, target, published)
        service = entry.get("service") or {}
        backup = service.get("backup") if service else None
        commands: list[list[str]] = []
        if backup:
            commands.append([str(Path(part).expanduser()) for part in backup["command"]])
        work.mkdir(parents=True, exist_ok=True)
        commands.append(pnpm.upgrade_command(str(work), raw, target))
        verify: dict = {"installed": target, "name": raw}
        state: dict = {"installed": installed}
        extra: list[str] = []
        if service:
            enabled = pnpm.service_enabled(env.run, service["label"])
            services[raw] = enabled
            state["service_enabled"] = enabled
            if enabled:
                commands.append(pnpm.restart_command(service["label"]))
                verify["health"] = service["health"]
                verify["version_field"] = service["version_field"]
            else:
                extra.append(
                    f"the LaunchAgent {service['label']} is disabled; "
                    "the plan does not restart it or read its health"
                )
            if backup:
                extra.append(
                    "rollback reinstalls the previous version and restarts the service; "
                    "the database backup is restored by hand"
                )
            else:
                extra.append("rollback reinstalls the previous version and restarts the service")
        else:
            extra.append("rollback reinstalls the previous version")
        actions.append(
            {
                "channel": "pnpm",
                "kind": "upgrade",
                "key": f"pnpm:{raw}",
                "name": raw,
                "from": installed,
                "to": target,
                "published": published,
                "advisories": advisory_ids,
                "exempt": False,
                "closure": [{"name": raw, "from": installed, "to": target}],
                "commands": commands,
                "verify": verify,
                "in_use_paths": pnpm.tool_paths(bin_folder, current["path"], raw),
                "before": {"files": {}, "state": state},
                "notes": _notes(publish_note, advisory_note, extra),
            }
        )
    if services:
        observations["pnpm"]["services"] = services


def _plan_mise(env: Env, names: list[str] | None, observations: dict, actions: list[dict]) -> None:
    entries = {e["name"]: e for e in env.catalog.entries("mise")}
    table = mise.rows(env.run)
    excluded = mise.excludes(env.run)
    config = mise.global_config(env.run)
    config_text = config.read_text(encoding="utf-8") if config.is_file() else ""
    if names is None:
        names = sorted(entries)
    seen: set[str] = set()
    for raw in names:
        if raw in seen:
            continue
        seen.add(raw)
        entry = entries.get(raw)
        if entry is None:
            raise PlanError(f"mise:{raw} is not declared in the catalog")
        rows = [row for row in table.get(raw, []) if row.get("installed", True)]
        if not rows:
            raise PlanError(f"mise:{raw} is declared but not installed")
        row = rows[0]
        installed = str(row.get("version"))
        requested = str(row.get("requested_version"))
        target = mise.latest(raw, env.run)
        if target == installed or moves_back(installed, target):
            continue
        want = "latest" if entry["version"] == "latest" else target
        published, publish_note = _publish(
            lambda fetch, n, v: mise.publish_time(fetch, env.gh, n, v), env.fetch, raw, target
        )
        advisory_ids, advisory_note = _advisories(env, "mise", raw, target, published)
        if raw.startswith("npm:"):
            advisory_ids, advisory_note = _advisories(
                env, "npm", raw.removeprefix("npm:"), target, published
            )
        install_path = row.get("install_path")
        actions.append(
            {
                "channel": "mise",
                "kind": "upgrade",
                "key": f"mise:{raw}",
                "name": raw,
                "from": installed,
                "to": target,
                "requested": want,
                "published": published,
                "advisories": advisory_ids,
                "exempt": bool(entry.get("owner_exempt")) or raw in excluded,
                "closure": [{"name": raw, "from": installed, "to": target}],
                "commands": mise.upgrade_commands(raw, want, requested, config, env.run),
                "verify": {"installed": target, "requested": want, "name": raw},
                "in_use_paths": [str(install_path)] if install_path else [],
                "before": {
                    "files": {"mise/config.toml": config_text},
                    "state": {"installed": installed, "requested": requested},
                },
                "catalog_followup": (
                    {"file": "catalog/tools.toml", "key": f"mise:{raw}", "version": target}
                    if entry["version"] != "latest" and entry["version"] != target
                    else None
                ),
                "notes": _notes(publish_note, advisory_note, []),
            }
        )


def _plan_go(env: Env, names: list[str] | None, observations: dict, actions: list[dict]) -> None:
    entries = {e["name"]: e for e in env.catalog.entries("go")}
    folder = go.bin_dir(env.run)
    observations["go"] = {"bin_dir": folder}
    if names is None:
        names = sorted(entries)
    proxy: str | None = None
    seen: set[str] = set()
    for raw in names:
        if raw in seen:
            continue
        seen.add(raw)
        if raw not in entries:
            raise PlanError(f"go:{raw} is not declared in the catalog")
        path = go.binary(folder, raw)
        if not path or not Path(path).is_file():
            raise PlanError(f"go:{raw} is declared but not installed")
        recorded = go.version(env.run, path)
        if recorded is None or recorded[1].startswith("("):
            raise PlanError(f"go:{raw}: the installed binary records no released module version")
        module, installed = recorded
        try:
            proxy = proxy or go.proxy(env.run)
            target, published = go.latest(env.fetch, proxy, module)
        except Exception as error:  # noqa: BLE001 -- a proxy or env that cannot be read names the target
            raise PlanError(f"go:{raw}: the module proxy could not be read: {error}") from error
        if target == installed or moves_back(installed, target):
            continue
        advisory_ids, advisory_note = _advisories(env, "go", module, target, published)
        actions.append(
            {
                "channel": "go",
                "kind": "upgrade",
                "key": f"go:{raw}",
                "name": raw,
                "from": installed,
                "to": target,
                "published": published,
                "advisories": advisory_ids,
                "exempt": False,
                "closure": [{"name": raw, "from": installed, "to": target}],
                "commands": [go.install_command(raw, target)],
                "verify": {"installed": target, "name": raw, "module": module, "binary": path},
                "in_use_paths": [path],
                "before": {"files": {}, "state": {"installed": installed, "module": module}},
                "notes": _notes(None, advisory_note, []),
            }
        )
