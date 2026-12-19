"""What can be upgraded on the host, each judged against the release age and its holds."""

import re
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

from toolchain_management.catalog import Catalog
from toolchain_management.channels import homebrew, npm, uv
from toolchain_management.process import Fetcher, Runner, checked

CHANNELS = ("homebrew", "uv", "npm")


def parse_age(text: str) -> int:
    """'24h' or '3d' to hours; anything else is refused."""
    match = re.fullmatch(r"\s*(\d+)\s*([hd])\s*", text or "")
    if not match:
        raise ValueError(f"release age {text!r} is not in hours or days")
    return int(match[1]) * (24 if match[2] == "d" else 1)


def read_age(source: str, run: Runner) -> int:
    """The release age in hours from its declared source, `mise:<setting>`, read on each run."""
    setting = source.removeprefix("mise:")
    return parse_age(
        checked(run(["mise", "settings", "get", setting], 30, None), f"mise settings get {setting}")
    )


def judge(item: dict, now: datetime, age_hours: int) -> dict:
    """Add age_ok: passed the release age, too young, or unknown; unknown never passes."""
    published = datetime.fromisoformat(item["published"]) if item["published"] else None
    item["age_ok"] = None if published is None else now - published >= timedelta(hours=age_hours)
    return item


def readers(
    catalog: Catalog, run: Runner, fetch: Fetcher, gh: Callable[[str], object], refresh: bool
) -> dict[str, Callable[[], list[dict]]]:
    entries = catalog.entries
    return {
        "homebrew": lambda: homebrew.census(entries("formula"), entries("cask"), run, gh, refresh),
        "uv": lambda: uv.census(entries("uv"), run, fetch),
        "npm": lambda: npm.census(entries("npm"), npm.executable(entries("mise"), run), run, fetch),
    }


def census(
    channels: Sequence[str],
    now: datetime,
    age_hours: int,
    read: dict[str, Callable[[], list[dict]]],
    refreshed: bool,
) -> dict:
    """Read the channels side by side; one channel failing does not hide the others."""

    def one(name: str) -> tuple[str, dict]:
        try:
            items = [judge(item, now, age_hours) for item in read[name]()]
            result: dict = {"candidates": items, "error": None}
        except Exception as error:  # noqa: BLE001 -- one channel failing must not hide the others
            result = {"candidates": [], "error": str(error)}
        if name == "homebrew":
            result["refreshed"] = refreshed
        return name, result

    with ThreadPoolExecutor(max_workers=len(channels)) as pool:
        results = dict(pool.map(one, channels))
    return {
        "generated_at": now.isoformat(timespec="seconds"),
        "age_hours": age_hours,
        "channels": {name: results[name] for name in channels},
    }


def ready(item: dict) -> bool:
    return bool(item["age_ok"]) and not item["holds"]


def report(result: dict) -> str:
    def local(text: str | None) -> str:
        return datetime.fromisoformat(text).astimezone().strftime("%m-%d %H:%M") if text else "-"

    lines = [f"Census at {local(result['generated_at'])}, release age {result['age_hours']} h"]
    for name, channel in result["channels"].items():
        if channel["error"]:
            lines.append(f"{name}: cannot be read: {channel['error']}")
            continue
        items = channel["candidates"]
        refreshed = "" if channel.get("refreshed", True) else " (metadata not refreshed)"
        count = sum(1 for item in items if ready(item))
        lines.append(f"{name}{refreshed}: {len(items)} newer, {count} past the age and not held")
        for item in items:
            age = {True: "past the age", False: "too young", None: "age unknown"}[item["age_ok"]]
            flags = [age] + (["major"] if item["major"] else []) + item["holds"]
            head = item["name"]
            if item["latest"]:
                published = local(item["published"])
                head += f" {item['installed']} -> {item['latest']}, published {published}"
            note = f" ({item['note']})" if item["note"] else ""
            lines.append(f"  {head}; {', '.join(flags)}{note}")
    return "\n".join(lines)
