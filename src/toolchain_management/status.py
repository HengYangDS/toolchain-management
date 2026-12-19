"""The host in one read: the catalog, how the host differs from it, and who owns the rest."""

from dataclasses import asdict

from toolchain_management.catalog import CHANNELS, Catalog
from toolchain_management.reconcile import LABELS, differing


def status(catalog: Catalog, reconciled: dict) -> dict:
    return {
        "catalog": str(catalog.root),
        "entries": {channel: len(catalog.entries(channel)) for channel in CHANNELS},
        "differing": differing(reconciled),
        "reconcile": reconciled,
        "unmanaged": [asdict(item) for item in catalog.policy.unmanaged],
    }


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
    return "\n".join(lines)
