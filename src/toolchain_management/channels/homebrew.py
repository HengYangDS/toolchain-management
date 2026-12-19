"""Homebrew: taps, formulae and casks."""

import json
import urllib.parse
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from toolchain_management.channels import (
    candidate,
    catalog_holds,
    compare,
    published_or_note,
    short,
)
from toolchain_management.process import DEFAULT_TIMEOUT, Runner, checked

ENV = {"HOMEBREW_NO_AUTO_UPDATE": "1", "HOMEBREW_NO_ENV_HINTS": "1"}
CENSUS_TIMEOUT = 180
# Homebrew's own taps; any other tap owner/name lives at owner/homebrew-name.
TAPS = {"homebrew/core": "Homebrew/homebrew-core", "homebrew/cask": "Homebrew/homebrew-cask"}


def reconcile_taps(entries: tuple[dict, ...], run: Runner) -> dict:
    out = checked(run(["brew", "tap"], DEFAULT_TIMEOUT, ENV), "brew tap")
    installed = [line.strip() for line in out.splitlines() if line.strip()]
    return compare([entry["name"] for entry in entries], installed)


def reconcile_formulae(entries: tuple[dict, ...], run: Runner) -> dict:
    out = checked(
        run(["brew", "info", "--json=v2", "--installed"], DEFAULT_TIMEOUT, ENV),
        "brew info --installed",
    )
    installed, requested = set(), set()
    for record in json.loads(out or "{}").get("formulae", []):
        name = short(record.get("full_name") or record["name"])
        installed.add(name)
        if any(item.get("installed_on_request") for item in record.get("installed", [])):
            requested.add(name)
    declared = [short(entry["name"]) for entry in entries]
    # installed_on_request is what `brew bundle dump` writes, including non-leaves such as rust.
    return {
        "declared": len(declared),
        "installed": len(installed),
        "requested": len(requested),
        "missing": sorted(set(declared) - installed),
        "undeclared": sorted(requested - set(declared)),
        "mismatch": [],
        "error": None,
    }


def reconcile_casks(entries: tuple[dict, ...], run: Runner) -> dict:
    out = checked(run(["brew", "list", "--cask"], DEFAULT_TIMEOUT, ENV), "brew list --cask")
    installed = [short(line.strip()) for line in out.splitlines() if line.strip()]
    return compare([short(entry["name"]) for entry in entries], installed)


def census(
    formulae: tuple[dict, ...],
    casks: tuple[dict, ...],
    run: Runner,
    gh: Callable[[str], object],
    refresh: bool,
) -> list[dict]:
    """Outdated formulae and casks, each with the time its newest version reached its tap."""
    if refresh:  # a stale list would leave out versions it has not seen
        checked(run(["brew", "update", "--quiet"], CENSUS_TIMEOUT, ENV), "brew update")
    outdated = json.loads(
        checked(run(["brew", "outdated", "--json=v2"], CENSUS_TIMEOUT, ENV), "brew outdated")
    )
    reasons = {"formulae": catalog_holds(formulae), "casks": catalog_holds(casks)}
    items, lookups = [], []
    for kind, flag, key in (("formulae", "--formula", "name"), ("casks", "--cask", "token")):
        entries = outdated.get(kind, [])
        if not entries:
            continue
        sources = _sources(run, kind, flag, key, [entry["name"] for entry in entries])
        for entry in entries:
            item = _candidate(entry, kind, reasons[kind])
            tap, path = sources.get(entry["name"], (None, None))
            if tap and path:
                lookups.append((item, tap_repo(tap), path))
            else:
                item["note"] = "publish time not read: no tap source path"
            items.append(item)
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda job: published_or_note(job[0], tap_arrival, gh, *job[1:]), lookups))
    return items


def _sources(run: Runner, kind: str, flag: str, key: str, names: list[str]) -> dict:
    code, info, _ = run(["brew", "info", "--json=v2", flag, *names], CENSUS_TIMEOUT, ENV)
    sources = {}
    if code == 0:
        for record in json.loads(info).get(kind, []):
            # brew outdated names a third-party formula by its full name (tap/name).
            for name in {record[key], record.get(f"full_{key}") or record[key]}:
                sources[name] = (record.get("tap"), record.get("ruby_source_path"))
    return sources


def _candidate(entry: dict, kind: str, reasons: dict[str, str]) -> dict:
    installed = entry["installed_versions"][-1]
    holds = (
        [f"brew pin at {entry.get('pinned_version') or installed}"] if entry.get("pinned") else []
    )
    if short(entry["name"]) in reasons:
        holds.append(reasons[short(entry["name"])])
    item = candidate("homebrew", entry["name"], installed, entry["current_version"], holds)
    item["kind"] = "cask" if kind == "casks" else "formula"
    return item


def tap_repo(tap: str) -> str:
    """homebrew/core to Homebrew/homebrew-core; owner/name to owner/homebrew-name."""
    return TAPS.get(tap) or "{}/homebrew-{}".format(*tap.split("/", 1))


def tap_arrival(gh: Callable[[str], object], repo: str, path: str) -> str:
    """When the newest commit to path reached the tap: its pull request's merge, else the commit."""
    commits = gh(f"repos/{repo}/commits?path={urllib.parse.quote(path)}&per_page=1")
    commit = commits[0]  # type: ignore[index]
    pulls = gh(f"repos/{repo}/commits/{commit['sha']}/pulls")
    merged = [pr["merged_at"] for pr in pulls if pr.get("merged_at")]  # type: ignore[union-attr]
    if merged:
        return max(merged, key=datetime.fromisoformat)
    return commit["commit"]["committer"]["date"]
