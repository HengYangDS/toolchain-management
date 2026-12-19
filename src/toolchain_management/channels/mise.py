"""mise global tools, with the version requested in mise's global configuration."""

import json

from toolchain_management.channels import compare
from toolchain_management.process import DEFAULT_TIMEOUT, Runner, checked


def reconcile(entries: tuple[dict, ...], run: Runner) -> dict:
    data = json.loads(
        checked(run(["mise", "ls", "--global", "--json"], DEFAULT_TIMEOUT, None), "mise ls") or "{}"
    )
    mismatches = []
    for entry in entries:
        rows = [row for row in data.get(entry["name"], []) if row.get("installed", True)]
        if rows:
            difference = _difference(entry, rows)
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
