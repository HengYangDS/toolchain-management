"""npm globals."""

import json
import urllib.parse

from toolchain_management.channels import (
    candidate,
    catalog_holds,
    compare,
    moves_back,
    published_or_note,
)
from toolchain_management.process import DEFAULT_TIMEOUT, Fetcher, Runner, checked, parse_json

CENSUS_TIMEOUT = 180
# npm's global prefix always holds npm itself: it is the channel's runtime, not a declared global.
RUNTIME = "npm"
RUNTIME_HOLD = "the npm channel's runtime; it moves with whatever installs it"
# The census and the planner ask npm for every newer release and judge the age themselves.
NO_AGE_ENV = {"npm_config_min_release_age": "0"}


def executable(mise_entries: tuple[dict, ...], run: Runner) -> str:
    """mise's npm when the catalog's mise channel declares npm, else the npm on PATH."""
    if any(entry["name"] == RUNTIME for entry in mise_entries):
        return checked(run(["mise", "which", "npm"], 30, None), "mise which npm").strip()
    return "npm"


def reconcile(entries: tuple[dict, ...], npm: str, run: Runner) -> dict:
    code, out, err = run([npm, "ls", "-g", "--depth=0", "--json"], DEFAULT_TIMEOUT, None)
    try:
        data = json.loads(out or "{}")
    except json.JSONDecodeError:
        data = None
    # npm ls exits 1 for extraneous or missing packages and still prints the full list.
    if code and not (isinstance(data, dict) and "dependencies" in data):
        raise RuntimeError(err.strip() or f"npm ls exited {code}")
    if not isinstance(data, dict):
        raise RuntimeError("npm ls returned no JSON object")
    installed = sorted(
        name
        for name, entry in data.get("dependencies", {}).items()
        if name != RUNTIME and not (isinstance(entry, dict) and entry.get("missing"))
    )
    return compare([entry["name"] for entry in entries], installed)


def outdated(npm: str, run: Runner, env: dict[str, str] | None = None) -> dict[str, dict]:
    """Each outdated global mapped to its npm outdated record.

    npm filters by its own min-release-age, so its latest can be older than a young install.
    """
    code, out, err = run([npm, "outdated", "-g", "--json"], CENSUS_TIMEOUT, env)
    if code not in (0, 1):  # npm outdated exits 1 when anything is outdated
        raise RuntimeError(err.strip() or f"npm outdated exited {code}")
    data = parse_json(out or "{}", "npm outdated")
    if not isinstance(data, dict):
        raise RuntimeError("npm outdated returned no package map")
    _refuse_error(data)
    return {
        name: entry
        for name, entry in data.items()
        if not moves_back(str(entry.get("current")), str(entry.get("latest")))
    }


def census(entries: tuple[dict, ...], npm: str, run: Runner, fetch: Fetcher) -> list[dict]:
    """Outdated globals with their registry publish time and holds."""
    data = outdated(npm, run, NO_AGE_ENV)
    reasons = catalog_holds(entries, str) | {RUNTIME: RUNTIME_HOLD}
    items = []
    for name, entry in sorted(data.items()):
        holds = [reasons[name]] if name in reasons else []
        item = candidate("npm", name, entry.get("current"), entry.get("latest"), holds)
        items.append(published_or_note(item, publish_time, fetch, name, entry.get("latest")))
    return items


def _refuse_error(data: dict) -> None:
    error = data.get("error")
    # A package named "error" is an ordinary entry with current/latest fields; npm's own error
    # object carries code/summary/detail and none of those.
    if isinstance(error, dict) and not any(k in error for k in ("current", "latest", "wanted")):
        detail = error.get("summary") or error.get("detail") or error.get("code") or error
        raise RuntimeError(f"npm outdated failed: {detail}")
    if isinstance(error, str) and len(data) == 1:
        raise RuntimeError(f"npm outdated failed: {error}")


def publish_time(fetch: Fetcher, name: str, version: str) -> str:
    document = fetch(f"https://registry.npmjs.org/{urllib.parse.quote(name, safe='@')}")
    return document["time"][version]  # type: ignore[index]


def installed(npm: str, run: Runner) -> dict[str, str]:
    """Each installed global's version, without the runtime and missing entries."""
    code, out, err = run([npm, "ls", "-g", "--depth=0", "--json"], DEFAULT_TIMEOUT, None)
    try:
        data = json.loads(out) if out.strip() else None
    except json.JSONDecodeError:
        data = None
    if not isinstance(data, dict) or "dependencies" not in data:
        raise RuntimeError(err.strip() or f"npm ls exited {code} without JSON")
    return {
        name: str(entry.get("version"))
        for name, entry in data.get("dependencies", {}).items()
        if name != RUNTIME and not (isinstance(entry, dict) and entry.get("missing"))
    }


def prefix(npm: str, run: Runner) -> str:
    """npm's global prefix: packages live under lib/node_modules and links under bin."""
    return checked(run([npm, "prefix", "-g"], 30, None), "npm prefix -g").strip()


def install_env(name: str) -> dict[str, str]:
    """The environment for installing a target the age gate approved: npm refuses an exact
    version inside its own min-release-age, so it excludes only the named package and its
    dependencies keep the age."""
    return {"npm_config_min_release_age_exclude": name}


def management_command(npm: str, name: str, version: str, allow_scripts: bool) -> list[str]:
    """Install one exact version of a global; lifecycle scripts only for a package the catalog
    marks as needing them."""
    cmd = [npm, "install", "-g", f"{name}@{version}"]
    if allow_scripts:
        cmd += ["--allow-scripts", name]
    return cmd


def tool_paths(npm_prefix: str, name: str) -> list[str]:
    """The two paths a running process of a global shows in its argv or executable."""
    return [
        f"{npm_prefix}/lib/node_modules/{name}",
        f"{npm_prefix}/bin/{name}",
    ]
