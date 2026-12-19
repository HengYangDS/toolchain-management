"""Compare the catalog with the installed host, channel by channel; read-only."""

from collections.abc import Callable, Sequence
from datetime import UTC, datetime

from toolchain_management.catalog import CHANNELS, Catalog
from toolchain_management.channels import go, homebrew, mas, mise, npm, pnpm, uv
from toolchain_management.process import Runner

LABELS = {
    "tap": "Homebrew taps",
    "formula": "Homebrew formulae",
    "cask": "Homebrew casks",
    "mas": "Mac App Store",
    "go": "Go tools",
    "npm": "npm globals",
    "uv": "uv tools",
    "pnpm": "pnpm globals",
    "mise": "mise global tools",
}


def readers(catalog: Catalog, run: Runner) -> dict[str, Callable[[], dict]]:
    """One reader per channel, each bound to its declared entries."""
    entries = catalog.entries
    return {
        "tap": lambda: homebrew.reconcile_taps(entries("tap"), run),
        "formula": lambda: homebrew.reconcile_formulae(entries("formula"), run),
        "cask": lambda: homebrew.reconcile_casks(entries("cask"), run),
        "mas": lambda: mas.reconcile(entries("mas"), run),
        "go": lambda: go.reconcile(entries("go"), run),
        "npm": lambda: npm.reconcile(entries("npm"), npm.executable(entries("mise"), run), run),
        "uv": lambda: uv.reconcile(entries("uv"), catalog.root, run),
        "pnpm": lambda: pnpm.reconcile(entries("pnpm"), run),
        "mise": lambda: mise.reconcile(entries("mise"), run),
    }


def reconcile(
    catalog: Catalog,
    channels: Sequence[str] = tuple(CHANNELS),
    run: Runner | None = None,
    read: dict[str, Callable[[], dict]] | None = None,
) -> dict:
    """Each requested channel's result; one channel failing does not hide the others."""
    read = read if read is not None else readers(catalog, run)  # type: ignore[arg-type]
    results = {}
    for channel in channels:
        try:
            results[channel] = read[channel]()
        except Exception as error:  # noqa: BLE001 -- one channel failing must not hide the others
            results[channel] = {
                "declared": len(catalog.entries(channel)),
                "installed": None,
                "missing": [],
                "undeclared": [],
                "mismatch": [],
                "error": str(error),
            }
    return {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "catalog": str(catalog.root),
        "channels": results,
    }


def differing(result: dict) -> list[str]:
    """The channels that failed or differ from the catalog."""
    return [
        channel
        for channel, r in result["channels"].items()
        if r["error"] or r["missing"] or r["undeclared"] or r["mismatch"]
    ]


def report(result: dict) -> str:
    stamp = datetime.fromisoformat(result["generated_at"]).astimezone().strftime("%Y-%m-%d %H:%M")
    lines = [f"Reconcile of {result['catalog']} at {stamp}"]
    for channel, r in result["channels"].items():
        label = LABELS[channel]
        if r["error"]:
            lines.append(f"{label}: cannot be read: {r['error']}")
            continue
        counts = f"declared {r['declared']}, installed {r['installed']}"
        if "requested" in r:
            counts += f" ({r['requested']} on request)"
        if not (r["missing"] or r["undeclared"] or r["mismatch"]):
            lines.append(f"{label}: agrees ({counts})")
            continue
        lines.append(f"{label}: {counts}")
        if r["missing"]:
            lines.append("  - declared, not installed: " + ", ".join(r["missing"]))
        if r["undeclared"]:
            lines.append("  - installed, not declared: " + ", ".join(r["undeclared"]))
        for m in r["mismatch"]:
            lines.append(
                f"  - {m['name']} differs: declared {m['declared']}; installed {m['installed']}"
            )
    bad = differing(result)
    total = len(result["channels"])
    lines.append(
        f"Result: {len(bad)} of {total} channels differ ({', '.join(bad)})."
        if bad
        else f"Result: all {total} channels agree."
    )
    return "\n".join(lines)
