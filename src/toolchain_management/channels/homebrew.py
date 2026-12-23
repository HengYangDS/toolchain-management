"""Homebrew: taps, formulae and casks."""

import json
import re
import urllib.parse
from collections.abc import Callable, Iterator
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
            tap, path, head = sources.get(entry["name"], (None, None, None))
            if tap and path:
                lookups.append((item, tap_repo(tap), path, head))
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
                sources[name] = tuple(
                    record.get(field) for field in ("tap", "ruby_source_path", "tap_git_head")
                )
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


def tap_arrival(gh: Callable[[str], object], repo: str, path: str, head: str | None) -> str:
    """When the newest commit to path as of `head` reached the tap: its merge, else the commit.

    `head` is the tap commit brew's metadata was read from, so a version brew does not know yet
    leaves the time alone.
    """
    at = f"&sha={head}" if head else ""
    commits = gh(f"repos/{repo}/commits?path={urllib.parse.quote(path)}&per_page=1{at}")
    commit = commits[0]  # type: ignore[index]
    pulls = gh(f"repos/{repo}/commits/{commit['sha']}/pulls")
    merged = [pr["merged_at"] for pr in pulls if pr.get("merged_at")]  # type: ignore[union-attr]
    if merged:
        return max(merged, key=datetime.fromisoformat)
    return commit["commit"]["committer"]["date"]


BUNDLE = re.compile(r"/Applications/[^/\n]+?\.app(?=/|$)")
FLAGS = {"formula": "--formula", "cask": "--cask"}
KEYS = {"formula": "formulae", "cask": "casks"}


def outdated(run: Runner) -> dict[str, list[dict]]:
    """The outdated formulae and casks; without --greedy, self-updating casks stay out."""
    out = checked(run(["brew", "outdated", "--json=v2"], CENSUS_TIMEOUT, ENV), "brew outdated")
    try:
        data = json.loads(out or "{}")
    except ValueError as error:
        raise RuntimeError(f"brew outdated returned invalid JSON: {error}") from error
    return {"formula": list(data.get("formulae", [])), "cask": list(data.get("casks", []))}


def cellar(run: Runner) -> str:
    out = checked(run(["brew", "--cellar"], DEFAULT_TIMEOUT, ENV), "brew --cellar")
    return out.strip()


def keg(cellar_path: str, name: str, version: str) -> str:
    return f"{cellar_path.rstrip('/')}/{short(name)}/{version}"


def installed_version(kind: str, name: str, run: Runner) -> str | None:
    """The newest installed version of one formula or cask, or None when it is not installed."""
    code, out, _ = run(["brew", "info", "--json=v2", FLAGS[kind], name], DEFAULT_TIMEOUT, ENV)
    if code != 0:
        return None
    try:
        records = json.loads(out or "{}").get(KEYS[kind], [])
    except ValueError:
        return None
    if not records:
        return None
    installed = records[0].get("installed")
    if kind == "cask":
        return installed or None
    # brew info sorts formula kegs by Homebrew's version order; the last is the newest.
    return installed[-1].get("version") if installed else None


def info(run: Runner, kind: str, name: str) -> dict:
    flag = FLAGS[kind]
    out = checked(
        run(["brew", "info", "--json=v2", flag, name], CENSUS_TIMEOUT, ENV), f"brew info {name}"
    )
    try:
        records = json.loads(out or "{}").get(KEYS[kind], [])
    except ValueError as error:
        raise RuntimeError(f"brew info {name} returned invalid JSON: {error}") from error
    return records[0] if records else {}


def _strings(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from _strings(key)
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)


def app_bundles(artifacts: object) -> list[str]:
    """The /Applications app bundles a cask's artifacts name, as targets or path prefixes."""
    found = set()
    for text in _strings(artifacts):
        found.update(BUNDLE.findall(text))
    for item in artifacts if isinstance(artifacts, list) else []:
        if not (isinstance(item, dict) and "app" in item):
            continue
        target = item.get("target")
        if isinstance(target, str) and target:
            if target.startswith("/"):
                found.add(target.rstrip("/"))
            elif not target.startswith("~"):
                found.add("/Applications/" + target.rstrip("/"))
            continue
        names = item["app"] if isinstance(item["app"], list) else [item["app"]]
        for name in names:
            if isinstance(name, str) and name:
                found.add(f"/Applications/{name if name.endswith('.app') else name + '.app'}")
    return sorted(found)


def cask_claims(record: dict, entry: dict | None) -> list[str]:
    """Every absolute path a cask claims: its artifact paths, then the entry's apps and paths."""
    claims = set(app_bundles(record.get("artifacts", [])))
    for text in _strings(record.get("artifacts", [])):
        if text.startswith("/"):
            claims.add(text.rstrip("/"))
    for field in ("apps", "paths"):
        claims.update(path.rstrip("/") for path in (entry or {}).get(field, []))
    return sorted(claims)


def publish_time(run: Runner, gh: Callable[[str], object], kind: str, name: str) -> str:
    """When the file brew would install one formula or cask from reached its tap."""
    record = info(run, kind, name)
    tap, path = record.get("tap"), record.get("ruby_source_path")
    if not tap or not path:
        raise RuntimeError(f"no tap source path for {name}")
    return tap_arrival(gh, tap_repo(tap), path, record.get("tap_git_head"))


def upgrade_command(kind: str, name: str) -> list[str]:
    return ["brew", "upgrade", FLAGS[kind], name]


def uninstall_command(name: str) -> list[str]:
    return ["brew", "uninstall", "--ignore-dependencies", "--formula", name]


def link_command(name: str) -> list[str]:
    return ["brew", "link", name]
