"""The host catalog: declared software (`tools.toml`) and policy (`policy.toml`), checked."""

import os
import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from toolchain_management.requirements import SPEC, UV_NAME, file_refs, normalize_name, resolve

# Each channel and the key of tools.toml that holds its entries, in report order.
CHANNELS = {
    "tap": "taps",
    "formula": "formulae",
    "cask": "casks",
    "mas": "mas",
    "go": "go",
    "npm": "npm",
    "uv": "uv",
    "pnpm": "pnpm",
    "mise": "mise",
}

FIELDS: dict[str, dict[str, type]] = {
    "taps": {"name": str, "url": str, "trusted": bool},
    "formulae": {
        "name": str,
        "desc": str,
        "note": str,
        "hold": str,
        "restart_service": str,
        "pin": bool,
        "link": bool,
        "trusted": bool,
    },
    "casks": {
        "name": str,
        "desc": str,
        "note": str,
        "hold": str,
        "trusted": bool,
        "args": dict,
        "apps": list,
        "paths": list,
    },
    "mas": {"name": str, "id": int},
    "go": {"name": str},
    "npm": {
        "name": str,
        "desc": str,
        "note": str,
        "hold": str,
        "follows": str,
        "allow_scripts": bool,
        "owner_exempt": bool,
    },
    "uv": {
        "name": str,
        "extras": list,
        "with": list,
        "spec": str,
        "path": str,
        "hold": str,
        "moves_with": list,
        "owner_exempt": bool,
    },
    "pnpm": {"name": str, "service": dict},
    "mise": {"name": str, "version": str, "owner_exempt": bool},
}

AGE_SOURCE = re.compile(r"mise:[A-Za-z0-9_.]+")
CONFIG_KEYS = {"catalog"}


class CatalogError(ValueError):
    """The catalog, or the configuration that names it, cannot be used."""


@dataclass(frozen=True)
class Unmanaged:
    source: str
    owner: str
    note: str = ""
    apps: tuple[str, ...] = ()
    paths: tuple[str, ...] = ()


@dataclass(frozen=True)
class Preflight:
    """The host's admission readings a batch must pass before it changes anything."""

    max_swap_used_gib: float
    memory_pressure_level: int
    host_admission_dir: str
    proof_bound_tools: tuple[str, ...]
    coordinate: tuple[str, ...]


@dataclass(frozen=True)
class Check:
    """A post-batch check: an HTTP health read or a set of files that must stay unchanged."""

    kind: str
    url: str = ""
    paths: tuple[str, ...] = ()
    when: tuple[str, ...] = ()


@dataclass(frozen=True)
class Policy:
    age_source: str
    actors: tuple[str, ...]
    unmanaged: tuple[Unmanaged, ...]
    advisories: tuple[str, ...] = ()
    state_dir: str = ""
    preflight: Preflight | None = None
    checks: tuple[Check, ...] = ()


@dataclass(frozen=True)
class Catalog:
    root: Path
    tools: Mapping[str, tuple[dict, ...]]
    policy: Policy

    def entries(self, channel: str) -> tuple[dict, ...]:
        return self.tools[channel]


def config_path(environ: Mapping[str, str]) -> Path:
    """The configuration file; a relative XDG_CONFIG_HOME is ignored, as XDG says."""
    base = environ.get("XDG_CONFIG_HOME", "")
    root = Path(base) if os.path.isabs(base) else Path.home() / ".config"
    return root / "toolchain-management" / "config.toml"


def locate(explicit: str | None, environ: Mapping[str, str]) -> Path:
    """The catalog directory: `--catalog`, else `catalog` in the user configuration file."""
    if explicit:
        return resolve(explicit, Path.cwd())
    path = config_path(environ)
    try:
        with path.open("rb") as handle:
            config = tomllib.load(handle)
    except FileNotFoundError:
        raise CatalogError(f"no catalog: pass --catalog or set catalog in {path}") from None
    except tomllib.TOMLDecodeError as error:
        raise CatalogError(f"{path}: {error}") from None
    except OSError as error:
        raise CatalogError(f"{path}: {error.strerror or error}") from None
    unknown = set(config) - CONFIG_KEYS
    if unknown:
        raise CatalogError(f"{path}: unknown key(s): {', '.join(sorted(unknown))}")
    if not isinstance(config.get("catalog"), str) or not config["catalog"]:
        raise CatalogError(f"{path}: catalog must name the catalog directory")
    return resolve(config["catalog"], path.parent)


def load(root: Path) -> Catalog:
    """Read and check both files of the catalog in `root`."""
    tools = _read(root / "tools.toml")
    policy = _read(root / "policy.toml")
    return Catalog(root, check_tools(tools, root), check_policy(policy))


def _read(path: Path) -> dict:
    try:
        with path.open("rb") as handle:
            return tomllib.load(handle)
    except tomllib.TOMLDecodeError as error:
        raise CatalogError(f"{path.name}: {error}") from None
    except OSError as error:
        raise CatalogError(f"{path}: {error.strerror or error}") from None


def check_tools(raw: object, root: Path) -> dict[str, tuple[dict, ...]]:
    """Check the parsed tools.toml; return every channel's entries, in file order."""
    if not isinstance(raw, dict):
        raise CatalogError("tools.toml must be a table")
    unknown = set(raw) - set(FIELDS)
    if unknown:
        raise CatalogError(f"tools.toml: unknown top-level key(s): {', '.join(sorted(unknown))}")
    result = {}
    for channel, key in CHANNELS.items():
        entries = raw.get(key, [])
        if not isinstance(entries, list):
            raise CatalogError(f"tools.toml: {key} must be a list of tables")
        seen: set[str] = set()
        for entry in entries:
            name = _check_entry(key, entry, root)
            if name in seen:
                raise CatalogError(f"tools.toml: duplicate name {name!r} in {key}")
            seen.add(name)
        result[channel] = tuple(dict(entry) for entry in entries)
    for channel, entries in result.items():
        for entry in entries:
            if "follows" in entry:
                _check_follows(channel, entry, result)
    return result


def _check_follows(channel: str, entry: dict, parsed: dict[str, tuple[dict, ...]]) -> None:
    target = entry["follows"]
    other, _, name = target.partition(":")
    if other not in CHANNELS or not name:
        raise CatalogError(
            f"tools.toml: {channel} {entry['name']}: follows must be <channel>:<name>"
        )
    if not any(item["name"] == name for item in parsed[other]):
        raise CatalogError(
            f"tools.toml: {channel} {entry['name']}: follows {target}, which is not declared"
        )


def _check_entry(key: str, entry: object, root: Path) -> str:
    if not isinstance(entry, dict):
        raise CatalogError(f"tools.toml: {key} entries must be tables")
    fields = FIELDS[key]
    name = entry.get("name")
    if not isinstance(name, str) or not name:
        raise CatalogError(f"tools.toml: every {key} entry needs a string name")
    where = f"tools.toml: {key} {name}"
    bad = set(entry) - set(fields)
    if bad:
        raise CatalogError(f"{where}: unknown field(s): {', '.join(sorted(bad))}")
    for field, kind in fields.items():
        if field not in entry:
            continue
        value = entry[field]
        if kind is int and isinstance(value, bool) or not isinstance(value, kind):
            raise CatalogError(f"{where}: {field} must be {kind.__name__}")
        if isinstance(value, str) and "\n" in value:
            raise CatalogError(f"{where}: {field} must be one line")
    if key == "mas" and "id" not in entry:
        raise CatalogError(f"{where}: id is required")
    if key == "mise" and not entry.get("version"):
        raise CatalogError(f"{where}: version is required")
    if key == "formulae" and entry.get("restart_service", "changed") != "changed":
        raise CatalogError(f'{where}: restart_service must be "changed"')
    if key == "casks":
        if "args" in entry:
            _check_cask_args(where, entry["args"])
        for field in ("apps", "paths"):
            if field in entry:
                _check_claims(where, field, entry[field])
    if key == "uv":
        _check_uv(where, entry, root)
    if key == "pnpm" and "service" in entry:
        _check_pnpm_service(where, entry["service"])
    if "moves_with" in entry and not all(isinstance(v, str) and v for v in entry["moves_with"]):
        raise CatalogError(f"{where}: moves_with must be a list of non-empty strings")
    return name


def _check_claims(where: str, field: str, value: object) -> tuple[str, ...]:
    """apps and paths: non-empty lists of absolute paths that claim installed software."""
    if not isinstance(value, list) or not value:
        raise CatalogError(f"{where}: {field} must be a non-empty list of absolute paths")
    for path in value:
        if not isinstance(path, str) or not path or "\n" in path:
            raise CatalogError(f"{where}: {field} must be a non-empty list of absolute paths")
        if field == "apps":
            inside = path.removeprefix("/Applications/")
            if inside == path or "/" in inside or not inside.endswith(".app") or inside == ".app":
                raise CatalogError(f"{where}: {field} must name /Applications/<name>.app bundles")
        elif path.rstrip("/") in ("", "~"):
            raise CatalogError(f"{where}: {field} must name a path below / or ~/")
        elif not (path.startswith("/") or path.startswith("~/")):
            raise CatalogError(f"{where}: {field} must be a non-empty list of absolute paths")
    return tuple(value)


def _check_cask_args(where: str, args: dict) -> None:
    if not all(isinstance(k, str) and isinstance(v, str) for k, v in args.items()):
        raise CatalogError(f"{where}: args must map strings to strings")
    if not all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k) for k in args):
        raise CatalogError(f"{where}: args keys must be Ruby identifiers")


def _check_pnpm_service(where: str, value: object) -> None:
    """A pnpm global's service: its LaunchAgent, health read and optional backup command."""
    if not isinstance(value, dict):
        raise CatalogError(f"{where}: service must be a table")
    unknown = set(value) - {"label", "health", "version_field", "backup"}
    if unknown:
        raise CatalogError(f"{where}: service has unknown key(s): {', '.join(sorted(unknown))}")
    for field in ("label", "health", "version_field"):
        text = value.get(field)
        if not isinstance(text, str) or not text or "\n" in text:
            raise CatalogError(f"{where}: service.{field} must be a non-empty one-line string")
    if not value["health"].startswith(("http://", "https://")):
        raise CatalogError(f"{where}: service.health must be an http or https URL")
    if "backup" in value:
        _check_pnpm_backup(where, value["backup"])


def _check_pnpm_backup(where: str, value: object) -> None:
    if not isinstance(value, dict):
        raise CatalogError(f"{where}: service.backup must be a table")
    unknown = set(value) - {"command", "file_field"}
    if unknown:
        raise CatalogError(
            f"{where}: service.backup has unknown key(s): {', '.join(sorted(unknown))}"
        )
    command = value.get("command")
    if (
        not isinstance(command, list)
        or not command
        or not all(isinstance(part, str) and part and "\n" not in part for part in command)
    ):
        raise CatalogError(f"{where}: service.backup.command must be a list of one-line strings")
    if "file_field" in value:
        field = value["file_field"]
        if not isinstance(field, str) or not field or "\n" in field:
            raise CatalogError(f"{where}: service.backup.file_field must be a one-line string")


def _check_uv(where: str, entry: dict, root: Path) -> None:
    name = entry["name"]
    if "[" in name or "]" in name:
        raise CatalogError(f"{where}: put extras in extras, not in the name")
    if not UV_NAME.fullmatch(name):
        raise CatalogError(f"{where}: expected a project name without a version or source")
    if name != normalize_name(name):
        raise CatalogError(f"{where}: name must be PEP 503 normalized, as {normalize_name(name)}")
    if "spec" in entry and "path" in entry:
        raise CatalogError(f"{where}: give spec or path, not both")
    if "spec" in entry and not SPEC.match(entry["spec"]):
        raise CatalogError(f"{where}: spec must be one exact version pin such as ==1.2.3")
    for field in ("extras", "with"):
        if field in entry and not all(isinstance(v, str) and v for v in entry[field]):
            raise CatalogError(f"{where}: {field} must be a list of non-empty strings")
    if "path" in entry and not entry["path"].strip():
        raise CatalogError(f"{where}: path must not be empty")
    refs = [("path", entry["path"])] if "path" in entry else []
    refs += [("with", ref) for item in entry.get("with", []) for ref in file_refs(item)]
    for field, ref in refs:
        if not ref:
            raise CatalogError(f"{where}: {field} has an empty file:// reference")
        if not os.path.exists(resolve(ref, root)):
            raise CatalogError(f"{where}: {field} refers to missing file {ref}")


def check_policy(raw: dict) -> Policy:
    """Check the parsed policy.toml."""
    unknown = set(raw) - {"age", "execution", "unmanaged", "preflight", "checks"}
    if unknown:
        raise CatalogError(f"policy.toml: unknown key(s): {', '.join(sorted(unknown))}")
    age = _table(raw, "age", {"source", "advisories"})
    source = age.get("source")
    if not isinstance(source, str) or not AGE_SOURCE.fullmatch(source):
        raise CatalogError("policy.toml: age.source must name a mise setting, as mise:<setting>")
    advisories = age.get("advisories", [])
    if not isinstance(advisories, list) or not all(a in ADVISORY_SOURCES for a in advisories):
        raise CatalogError(
            f"policy.toml: age.advisories must list sources among {sorted(ADVISORY_SOURCES)}"
        )
    execution = _table(raw, "execution", {"actors", "state_dir"})
    actors = execution.get("actors", [])
    if not isinstance(actors, list) or not all(
        isinstance(a, str) and a and "\n" not in a for a in actors
    ):
        raise CatalogError("policy.toml: execution.actors must be a list of one-line strings")
    state_dir = execution.get("state_dir", "")
    if not isinstance(state_dir, str) or (state_dir and "\n" in state_dir):
        raise CatalogError("policy.toml: execution.state_dir must be one line")
    unmanaged = raw.get("unmanaged", [])
    if not isinstance(unmanaged, list):
        raise CatalogError("policy.toml: unmanaged must be a list of tables")
    checks = raw.get("checks", [])
    if not isinstance(checks, list):
        raise CatalogError("policy.toml: checks must be an array of tables")
    return Policy(
        source,
        tuple(actors),
        tuple(_unmanaged(item) for item in unmanaged),
        tuple(advisories),
        state_dir,
        _preflight(raw) if "preflight" in raw else None,
        tuple(_check(item) for item in checks),
    )


ADVISORY_SOURCES = {"osv"}
PREFLIGHT_KEYS = (
    "max_swap_used_gib",
    "memory_pressure_level",
    "host_admission_dir",
    "proof_bound_tools",
    "coordinate",
)


def _preflight(raw: dict) -> Preflight:
    table = _table(raw, "preflight", set(PREFLIGHT_KEYS))
    missing = [key for key in PREFLIGHT_KEYS if key not in table]
    if missing:
        raise CatalogError(f"policy.toml: preflight is missing {', '.join(missing)}")
    limit = table["max_swap_used_gib"]
    if isinstance(limit, bool) or not isinstance(limit, int | float) or limit <= 0:
        raise CatalogError("policy.toml: preflight.max_swap_used_gib must be a positive number")
    level = table["memory_pressure_level"]
    if isinstance(level, bool) or not isinstance(level, int):
        raise CatalogError("policy.toml: preflight.memory_pressure_level must be an integer")
    directory = table["host_admission_dir"]
    if not isinstance(directory, str) or not directory or "\n" in directory:
        raise CatalogError("policy.toml: preflight.host_admission_dir must be one line")
    lists = {}
    for key in ("proof_bound_tools", "coordinate"):
        value = table[key]
        if not isinstance(value, list) or not all(isinstance(v, str) and v for v in value):
            raise CatalogError(f"policy.toml: preflight.{key} must be a list of tool keys")
        lists[key] = tuple(value)
    return Preflight(limit, level, directory, lists["proof_bound_tools"], lists["coordinate"])


def _check(item: object) -> Check:
    if not isinstance(item, dict):
        raise CatalogError("policy.toml: checks entries must be tables")
    unknown = set(item) - {"kind", "url", "paths", "when"}
    if unknown:
        raise CatalogError(f"policy.toml: checks: unknown key(s): {', '.join(sorted(unknown))}")
    kind = item.get("kind")
    when = item.get("when")
    if not isinstance(when, list) or not when or not all(isinstance(w, str) and w for w in when):
        raise CatalogError("policy.toml: checks: when must be a non-empty list of tool patterns")
    if kind == "http":
        url = item.get("url")
        if (
            not isinstance(url, str)
            or not url.startswith(("http://", "https://"))
            or "paths" in item
        ):
            raise CatalogError("policy.toml: checks: http needs a url and no paths")
        return Check(kind, url=url, when=tuple(when))
    if kind == "unchanged":
        paths = item.get("paths")
        if (
            not isinstance(paths, list)
            or not paths
            or not all(isinstance(p, str) and p for p in paths)
            or "url" in item
        ):
            raise CatalogError("policy.toml: checks: unchanged needs paths and no url")
        return Check(kind, paths=tuple(paths), when=tuple(when))
    raise CatalogError("policy.toml: checks: kind must be http or unchanged")


def _table(raw: dict, key: str, allowed: set[str]) -> dict:
    table = raw.get(key, {})
    if not isinstance(table, dict):
        raise CatalogError(f"policy.toml: {key} must be a table")
    unknown = set(table) - allowed
    if unknown:
        raise CatalogError(f"policy.toml: {key}: unknown key(s): {', '.join(sorted(unknown))}")
    return table


def _unmanaged(item: object) -> Unmanaged:
    if not isinstance(item, dict):
        raise CatalogError("policy.toml: unmanaged entries must be tables")
    unknown = set(item) - {"source", "owner", "note", "apps", "paths"}
    if unknown:
        raise CatalogError(f"policy.toml: unmanaged: unknown key(s): {', '.join(sorted(unknown))}")
    values = [item.get(key, "") for key in ("source", "owner", "note")]
    if not all(isinstance(v, str) and "\n" not in v for v in values) or not all(values[:2]):
        raise CatalogError("policy.toml: each unmanaged entry needs a one-line source and owner")
    claims = {
        field: _check_claims(f"policy.toml: unmanaged {values[0]}", field, item[field])
        for field in ("apps", "paths")
        if field in item
    }
    return Unmanaged(
        values[0], values[1], values[2], claims.get("apps", ()), claims.get("paths", ())
    )
