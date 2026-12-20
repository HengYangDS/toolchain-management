"""Read-only ownership discovery: installed apps and PATH executables that nothing claims.

A claim is a declared cask's artifacts, apps and paths, an App Store receipt, an [[unmanaged]]
entry's apps and paths, a channel prefix read from the package manager, or a system directory.
A claim source that cannot be read is reported as an error, never called unclaimed.
"""

import json
import os
from pathlib import Path

from toolchain_management.catalog import Catalog
from toolchain_management.channels import homebrew, short
from toolchain_management.process import Runner

APPLICATIONS = "/Applications"
SYSTEM_DIRS = ("/bin", "/sbin", "/usr/bin", "/usr/sbin", "/System", "/Library/Apple")
PREFIX_TIMEOUT = 30


def _under(path: str, prefix: str) -> bool:
    return path == prefix or path.startswith(prefix.rstrip("/") + "/")


def _overlaps(a: str, b: str) -> bool:
    return _under(a, b) or _under(b, a)


def _rebase(path: str, applications: str) -> str:
    """A claim under /Applications names the same place under the scanned applications root."""
    root = applications.rstrip("/")
    if root != APPLICATIONS and path.startswith(APPLICATIONS + "/"):
        return root + path[len(APPLICATIONS) :]
    return path


def _cask_claims(catalog: Catalog, run: Runner, applications: str) -> tuple[list[str], list[str]]:
    entries = catalog.entries("cask")
    if not entries:
        return [], []
    cmd = ["brew", "info", "--json=v2", "--cask", *(entry["name"] for entry in entries)]
    code, out, err = run(cmd, homebrew.CENSUS_TIMEOUT, homebrew.ENV)
    if code:
        return [], [f"brew info --json=v2 --cask: {err.strip() or code}"]
    try:
        records = {}
        data = json.loads(out or "{}")
    except ValueError as error:
        return [], [f"brew info --json=v2 --cask: invalid JSON: {error}"]
    for record in data.get("casks", []):
        for key in (record.get("token"), record.get("full_token")):
            if key:
                records[key] = record
    claims = []
    for entry in entries:
        record = records.get(entry["name"]) or records.get(short(entry["name"]), {})
        claims += [
            _rebase(str(Path(path).expanduser()).rstrip("/"), applications)
            for path in homebrew.cask_claims(record, entry)
        ]
    return claims, []


def _unmanaged_claims(catalog: Catalog, applications: str) -> list[str]:
    return [
        _rebase(str(Path(path).expanduser()).rstrip("/"), applications)
        for item in catalog.policy.unmanaged
        for path in (*item.apps, *item.paths)
    ]


def _mise_dirs(out: str) -> list[str] | None:
    try:
        dirs = json.loads(out).get("dirs", {})
    except ValueError, AttributeError:
        return None
    values = [dirs.get("data", ""), dirs.get("shims", ""), dirs.get("system_shims", "")]
    return values if any(values) else None


def _go_dirs(out: str) -> list[str]:
    lines = out.splitlines()
    gobin = lines[0].strip() if lines else ""
    gopath = lines[1].strip() if len(lines) > 1 else ""
    return [gobin, f"{gopath}/bin" if gopath else ""]


def prefixes(run: Runner) -> tuple[list[str], list[str]]:
    """Channel prefixes read from the package managers; an unread one is an error."""
    found: list[str] = []
    errors: list[str] = []

    def ask(cmd: list[str], extract, any_exit: bool = False) -> None:
        code, out, err = run(cmd, PREFIX_TIMEOUT, None)
        values = extract(out)
        if values is None or (code and not any_exit):
            errors.append(f"{' '.join(cmd)}: {err.strip() or code}")
            return
        found.extend(str(Path(p).expanduser()).rstrip("/") for p in values if p)

    def single(out: str) -> list[str] | None:
        return [out.strip()] if out.strip() else None

    ask(["brew", "--prefix"], single)
    # mise doctor exits 1 while reporting problems and still prints its dirs.
    ask(["mise", "doctor", "--json"], _mise_dirs, any_exit=True)
    ask(["uv", "tool", "dir", "--bin"], single)
    ask(["pnpm", "bin", "-g"], single)
    ask(["go", "env", "GOBIN", "GOPATH"], _go_dirs)
    ask(["npm", "prefix", "-g"], single)
    return found, errors


def _apps(folder: Path) -> list[str]:
    if not folder.is_dir():
        return []
    return sorted(str(p) for p in folder.iterdir() if p.suffix == ".app" and p.is_dir())


def _owner(resolved: str, claims: list[str]) -> str | None:
    matches = [path for path in claims if _under(resolved, path)]
    return max(matches, key=len) if matches else None


def _executables(
    roots: list[str], claims: list[str], prefixes: list[str], bundles: list[str]
) -> list[dict]:
    found = []
    seen: set[str] = set()
    for raw in roots:
        if not raw or not raw.startswith("/") or raw in seen:
            continue
        seen.add(raw)
        if any(_under(raw, root) for root in SYSTEM_DIRS):
            continue
        if any(_under(raw, prefix) for prefix in prefixes):
            continue
        try:
            items = list(os.scandir(raw))
        except OSError:
            continue
        for item in items:
            if not item.is_file(follow_symlinks=True) or not os.access(item.path, os.X_OK):
                continue
            resolved = os.path.realpath(item.path)
            if _owner(resolved, claims) is not None:
                continue
            found.append(
                {"path": item.path, "resolved": resolved, "owner": _owner(resolved, bundles)}
            )
    return sorted(found, key=lambda item: item["path"])


def discover(
    catalog: Catalog,
    run: Runner,
    applications: str = APPLICATIONS,
    path: str | None = None,
) -> dict:
    """The apps and PATH executables that nothing claims, and any claim source not read."""
    cask_claims, errors = _cask_claims(catalog, run, applications)
    claims = cask_claims + _unmanaged_claims(catalog, applications)
    found_prefixes, prefix_errors = prefixes(run)
    bundles = _apps(Path(applications))
    apps = []
    executables = []
    if not errors:
        store = [app for app in bundles if (Path(app) / "Contents" / "_MASReceipt").exists()]
        claimed = [
            app
            for app in bundles
            if app not in store and any(_overlaps(app, claim) for claim in claims)
        ]
        apps = [{"path": app} for app in bundles if app not in store and app not in claimed]
        # An unread cask source could claim any executable, so none is called unclaimed.
        if not prefix_errors:
            roots = (os.environ.get("PATH", "") if path is None else path).split(os.pathsep)
            executables = _executables(
                roots, claims + store + claimed, found_prefixes, [item["path"] for item in apps]
            )
    return {"apps": apps, "executables": executables, "errors": errors + prefix_errors}
