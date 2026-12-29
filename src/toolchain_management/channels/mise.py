"""mise global tools, with the version requested in mise's global configuration."""

import json
import urllib.parse
from collections.abc import Callable
from pathlib import Path

from toolchain_management.channels import compare
from toolchain_management.process import DEFAULT_TIMEOUT, Fetcher, Runner, checked, parse_json


def reconcile(entries: tuple[dict, ...], run: Runner) -> dict:
    data = rows(run)
    mismatches = []
    for entry in entries:
        found = [row for row in data.get(entry["name"], []) if row.get("installed", True)]
        if found:
            difference = _difference(entry, found)
            if difference:
                mismatches.append(difference)
    installed = sorted(
        name for name, rows in data.items() if any(row.get("installed", True) for row in rows)
    )
    result = compare([entry["name"] for entry in entries], installed)
    result["mismatch"] = mismatches
    return result


def _difference(entry: dict, rows: list[dict]) -> dict | None:
    versions = sorted({str(row.get("version")) for row in rows})
    requested = sorted({str(row.get("requested_version")) for row in rows})
    declared = entry["version"]
    if declared == "latest":
        installed = None if requested == ["latest"] else "requested " + ", ".join(requested)
    elif declared not in versions:
        installed = ", ".join(versions)
    elif requested != [declared]:
        installed = "requested " + ", ".join(requested)
    else:
        installed = None
    return (
        {"name": entry["name"], "declared": declared, "installed": installed} if installed else None
    )


# --- Plan, apply and rollback -------------------------------------------------------------


def rows(run: Runner) -> dict[str, list[dict]]:
    """Every global tool's rows, listed from the root directory, where no project or home config
    can shadow a global tool the caller's directory also pins."""
    return parse_json(
        checked(
            run(["mise", "-C", "/", "ls", "--global", "--json"], DEFAULT_TIMEOUT, None),
            "mise ls",
        )
        or "{}",
        "mise ls",
    )


def latest(name: str, run: Runner) -> str:
    """The newest version mise offers for a tool; it skips one still inside the release age."""
    out = checked(run(["mise", "latest", name], DEFAULT_TIMEOUT, None), f"mise latest {name}")
    lines = [line.strip() for line in out.splitlines() if line.strip()]
    if not lines:
        raise RuntimeError(f"mise latest {name} named no version")
    return lines[-1]


def global_command(*args: str) -> list[str]:
    """A mise command from the home directory, so a project config in the caller's directory,
    such as a repository's `locked = true`, does not apply to a global tool."""
    return ["mise", "-C", str(Path.home()), *args]


def use_command(name: str, version: str) -> list[str]:
    return global_command("use", "--global", f"{name}@{version}")


def locked(run: Runner) -> bool:
    """Whether the home directory's mise settings run in locked mode."""
    try:
        out = checked(
            run(["mise", "-C", str(Path.home()), "settings", "get", "locked"], 30, None),
            "mise settings get locked",
        )
    except RuntimeError:
        return False
    return out.strip() == "true"


def upgrade_commands(
    name: str, version: str, requested: str, config: Path, run: Runner
) -> list[list[str]]:
    """The commands for one global tool. A lockfile entry decides a use only for the request it
    was resolved for, so the lock moves first only when the config already asks for `version`;
    when the request differs, `mise use` resolves the new request and a lock first would keep
    the old specifier, which the use then refuses."""
    use = use_command(name, version)
    if requested == version and ((config.parent / "mise.lock").is_file() or locked(run)):
        return [global_command("lock", "--global", f"{name}@{version}"), use]
    return [use]


def global_config(run: Runner) -> Path:
    """The global config file mise writes, listed from the home directory to skip project files."""
    files = parse_json(
        checked(
            run(["mise", "-C", str(Path.home()), "config", "ls", "--json"], DEFAULT_TIMEOUT, None),
            "mise config ls",
        )
        or "[]",
        "mise config ls",
    )
    for item in files:
        if item.get("tools"):
            return Path(item["path"])
    raise RuntimeError("mise names no global config file with tools")


def excludes(run: Runner) -> list[str]:
    """The tools mise's minimum_release_age setting exempts."""
    try:
        out = checked(
            run(["mise", "settings", "get", "minimum_release_age_excludes"], 30, None),
            "mise settings get minimum_release_age_excludes",
        )
    except RuntimeError:
        return []
    try:
        value = json.loads(out)
    except ValueError:
        return []
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


def publish_time(fetch: Fetcher, gh: Callable[[str], object], name: str, version: str) -> str:
    """A mise tool's publish time: the GitHub release's or the npm registry's."""
    if name.startswith("github:"):
        repo = name.removeprefix("github:")
        releases = gh(f"repos/{repo}/releases?per_page=50")
        for release in releases if isinstance(releases, list) else []:
            tag = str(release.get("tag_name", ""))
            if tag in (version, f"v{version}"):
                return str(release["published_at"])
        raise RuntimeError(f"no GitHub release names {version}")
    if name == "npm" or name.startswith("npm:"):
        package = name.removeprefix("npm:") or "npm"
        document = fetch(f"https://registry.npmjs.org/{urllib.parse.quote(package, safe='@')}")
        return document["time"][version]
    raise RuntimeError(f"no publish-time source for mise tool {name}")
