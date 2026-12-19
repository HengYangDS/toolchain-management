"""npm globals."""

import json
import urllib.parse

from toolchain_management.channels import candidate, catalog_holds, compare, published_or_note
from toolchain_management.process import DEFAULT_TIMEOUT, Fetcher, Runner, checked

CENSUS_TIMEOUT = 180
# npm's global prefix always holds npm itself: it is the channel's runtime, not a declared global.
RUNTIME = "npm"
RUNTIME_HOLD = "the npm channel's runtime; it moves with whatever installs it"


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


def census(entries: tuple[dict, ...], npm: str, run: Runner, fetch: Fetcher) -> list[dict]:
    """Outdated globals with their registry publish time and holds."""
    code, out, err = run([npm, "outdated", "-g", "--json"], CENSUS_TIMEOUT, None)
    if code not in (0, 1):  # npm outdated exits 1 when anything is outdated
        raise RuntimeError(err.strip() or f"npm outdated exited {code}")
    data = json.loads(out or "{}")
    if not isinstance(data, dict):
        raise RuntimeError("npm outdated returned no package map")
    _refuse_error(data)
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
