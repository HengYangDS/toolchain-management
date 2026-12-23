"""Mac App Store apps, compared by App Store id."""

import json
import plistlib
import re
from pathlib import Path
from xml.parsers.expat import ExpatError

from toolchain_management.process import DEFAULT_TIMEOUT, Runner, checked

LINE = re.compile(r"^\s*(\d+)\s+(.*?)\s+\(([^)]+)\)\s*$")


def reconcile(entries: tuple[dict, ...], run: Runner) -> dict:
    out = checked(run(["mas", "list"], DEFAULT_TIMEOUT, None), "mas list")
    installed = {match[1]: match[2] for match in map(LINE.match, out.splitlines()) if match}
    declared = {str(entry["id"]): entry["name"] for entry in entries}
    return {
        "declared": len(declared),
        "installed": len(installed),
        "missing": sorted(
            f"{name} ({key})" for key, name in declared.items() if key not in installed
        ),
        "undeclared": sorted(
            f"{name} ({key})" for key, name in installed.items() if key not in declared
        ),
        "mismatch": [],
        "error": None,
    }


def records(out: str) -> list[dict]:
    """The JSON objects mas prints, one per line."""
    return [json.loads(line) for line in out.splitlines() if line.strip()]


def installed(run: Runner) -> dict[str, dict]:
    out = checked(run(["mas", "list", "--json"], DEFAULT_TIMEOUT, None), "mas list --json")
    return {str(record["adamID"]): record for record in records(out)}


def outdated(run: Runner) -> dict[str, dict]:
    out = checked(run(["mas", "outdated", "--json"], DEFAULT_TIMEOUT, None), "mas outdated")
    return {str(record["adamID"]): record for record in records(out)}


def spotlight(run: Runner) -> bool:
    """Whether Spotlight indexes the boot volume; the mas lists are empty while it is off."""
    out = checked(run(["mdutil", "-s", "/"], 30, None), "mdutil -s /")
    if "Indexing enabled" in out:
        return True
    if "Indexing disabled" in out:
        return False
    raise RuntimeError(f"mdutil -s / names no indexing state: {out.strip()!r}")


def bundle(path: str) -> str:
    """The app path a running process shows, without the data volume's firmlink prefix."""
    return path.removeprefix("/System/Volumes/Data") or path


def bundle_version(path: str) -> str | None:
    """The version in the app bundle; mas lists a new bundle only once Spotlight indexes it."""
    data = (Path(path) / "Contents" / "Info.plist").read_bytes()
    try:
        return plistlib.loads(data).get("CFBundleShortVersionString")
    except ExpatError as error:
        raise ValueError(f"{path}: unreadable Info.plist: {error}") from error


def upgrade_command(app_id: object) -> list[str]:
    return ["mas", "upgrade", str(app_id)]
