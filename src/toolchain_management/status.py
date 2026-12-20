"""The host in one read: the catalog, how the host differs from it, and who owns the rest."""

from dataclasses import asdict

from toolchain_management.catalog import CHANNELS, Catalog
from toolchain_management.reconcile import LABELS, differing


def status(catalog: Catalog, reconciled: dict, discovered: dict) -> dict:
    return {
        "catalog": str(catalog.root),
        "entries": {channel: len(catalog.entries(channel)) for channel in CHANNELS},
        "differing": differing(reconciled),
        "reconcile": reconciled,
        "unmanaged": [asdict(item) for item in catalog.policy.unmanaged],
        "discovery": discovered,
    }


def unclaimed(result: dict) -> bool:
    """True when discovery found something no claim covers or could not read a claim source."""
    found = result["discovery"]
    return bool(found["apps"] or found["executables"] or found["errors"])


def report(result: dict) -> str:
    counts = ", ".join(f"{LABELS[channel]} {n}" for channel, n in result["entries"].items())
    lines = [f"Catalog {result['catalog']}: loaded; {counts}"]
    if result["differing"]:
        names = ", ".join(LABELS[channel] for channel in result["differing"])
        lines.append(f"Reconcile: {names} differ; run `toolchain reconcile` for the entries")
    else:
        lines.append("Reconcile: every channel agrees")
    lines.append("Owned elsewhere:")
    for item in result["unmanaged"]:
        note = f" ({item['note']})" if item["note"] else ""
        lines.append(f"  - {item['source']}: {item['owner']}{note}")
    found = result["discovery"]
    for error in found["errors"]:
        lines.append(f"Ownership discovery could not read a source: {error}")
    if not unclaimed(result):
        lines.append("Ownership discovery: nothing unclaimed")
        return "\n".join(lines)
    if found["apps"]:
        lines.append(f"Unclaimed apps ({len(found['apps'])}):")
        lines += [f"  - {item['path']}" for item in found["apps"]]
    if found["executables"]:
        lines.append(f"Unclaimed PATH executables ({len(found['executables'])}):")
        for item in found["executables"]:
            resolved = f" -> {item['resolved']}" if item["resolved"] != item["path"] else ""
            owner = f" (owner candidate: {item['owner']})" if item["owner"] else ""
            lines.append(f"  - {item['path']}{resolved}{owner}")
    return "\n".join(lines)
