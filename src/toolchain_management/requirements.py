"""Python package names and requirements as uv writes them, and file references as URLs."""

import os
import re
from collections.abc import Mapping
from pathlib import Path
from urllib.parse import unquote

FILE_URL = re.compile(r"file://(?!/)([^\s]*)")
ABS_FILE_URL = re.compile(r"file://(/[^\s]*)")
SPEC = re.compile(r"^==[0-9][0-9A-Za-z.+!_-]*$")
UV_NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?")
REQUIREMENT = re.compile(r"([A-Za-z0-9][A-Za-z0-9_.-]*)(?:\[([^\]]*)\])?")


def normalize_name(name: str) -> str:
    """PEP 503 name: lowercase, runs of - _ . become one -."""
    return re.sub(r"[-_.]+", "-", name).lower()


def file_url(path: str | Path) -> str:
    """An absolute filesystem path as a percent-encoded file:// URL."""
    return Path(path).as_uri()


def resolve(ref: str, base: Path) -> Path:
    """A `~/` reference against home, a relative one against base; links are not followed."""
    if ref.startswith("~/"):
        return Path.home() / ref[2:]
    return Path(os.path.normpath(base / ref))


def file_refs(text: str) -> list[str]:
    """Each file:// reference in a requirement: relative and `~/` as written, absolute as paths."""
    relative = [match.group(1) for match in FILE_URL.finditer(text)]
    return relative + [unquote(match.group(1)) for match in ABS_FILE_URL.finditer(text)]


def expand_file_urls(text: str, base: Path) -> str:
    """Replace relative or `~/` file:// references with absolute file URLs."""
    return FILE_URL.sub(lambda match: file_url(resolve(match.group(1), base)), text)


def normalize_requirement(text: str) -> str:
    """One PEP 508 requirement with its name normalized, extras sorted and spaces dropped."""
    match = REQUIREMENT.match(text)
    if not match:
        return text
    normalized = normalize_name(match.group(1))
    if match.group(2) is not None:
        extras = sorted(part.strip() for part in match.group(2).split(",") if part.strip())
        normalized += "[" + ",".join(extras) + "]"
    rest = text[match.end() :]
    if rest.lstrip().startswith("@"):
        return normalized + " @ " + rest.lstrip()[1:].strip()
    return normalized + re.sub(r"\s+", "", rest)


def requirement_text(requirement: Mapping[str, object]) -> str:
    """A uv receipt requirement as the same normalized text."""
    text = normalize_name(str(requirement["name"]))
    extras = requirement.get("extras")
    if isinstance(extras, list) and extras:
        text += "[" + ",".join(sorted(str(e) for e in extras)) + "]"
    if requirement.get("specifier"):
        text += str(requirement["specifier"])
    for field in ("path", "directory"):
        if requirement.get(field):
            text += " @ " + file_url(str(requirement[field]))
    return text
