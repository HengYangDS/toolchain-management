"""One module per package manager; the shared shapes of their results live here."""

import re
from collections.abc import Callable, Iterable, Sequence


def short(name: str) -> str:
    """A tap-qualified name's last part: `owner/tap/tool` to `tool`."""
    return name.rsplit("/", 1)[-1]


def compare(
    declared: Sequence[str], installed: Sequence[str], mismatches: Iterable[dict] = ()
) -> dict:
    """One channel's reconcile result from its declared and installed names."""
    declared_set, installed_set = set(declared), set(installed)
    return {
        "declared": len(declared),
        "installed": len(installed),
        "missing": sorted(declared_set - installed_set),
        "undeclared": sorted(installed_set - declared_set),
        "mismatch": list(mismatches),
        "error": None,
    }


def catalog_holds(entries: Iterable[dict], key: Callable[[str], str] = short) -> dict[str, str]:
    """Each held entry's name, under `key`, mapped to its declared reason."""
    return {key(entry["name"]): entry["hold"] for entry in entries if entry.get("hold")}


def is_major(installed: str | None, latest: str | None) -> bool | None:
    """A change of the first number, or of the second while the first is 0."""
    old, new = (re.findall(r"\d+", version or "") for version in (installed, latest))
    if not old or not new:
        return None
    if old[0] != new[0]:
        return True
    return old[0] == "0" and len(old) > 1 and len(new) > 1 and old[1] != new[1]


# A PEP 440 epoch (1!2.0) restarts the numbering, so such a version is not compared.
RELEASE = re.compile(r"(?!\d+!)v?(\d+(?:\.\d+)*)(?:\.post(\d+))?")


def _release(version: str) -> tuple[list[int], int] | None:
    match = RELEASE.match(version)
    if not match:
        return None
    numbers = [int(number) for number in match[1].split(".")]
    while numbers and not numbers[-1]:
        numbers.pop()
    return numbers, int(match[2] or 0)


def moves_back(installed: str, target: str) -> bool:
    """Whether target is an older release; versions apart only in a pre-release part are not."""
    old, new = _release(installed), _release(target)
    return old is not None and new is not None and new < old


def candidate(
    channel: str,
    name: str,
    installed: str | None,
    latest: str | None,
    holds: Iterable[str] = (),
    note: str | None = None,
) -> dict:
    """One upgrade the census reports, before its publish time and age are known."""
    return {
        "channel": channel,
        "name": name,
        "installed": installed,
        "latest": latest,
        "published": None,
        "major": is_major(installed, latest),
        "holds": list(holds),
        "note": note,
    }


def published_or_note(item: dict, reader: Callable[..., str], *args: object) -> dict:
    """Fill in the publish time; a registry miss leaves it unknown and says why."""
    try:
        item["published"] = reader(*args)
    except Exception as error:  # noqa: BLE001 -- a miss leaves age_ok unknown, never a pass
        item["note"] = f"publish time not read: {error}"
    return item
