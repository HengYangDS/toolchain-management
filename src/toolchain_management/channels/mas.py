"""Mac App Store apps, compared by App Store id."""

import re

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
