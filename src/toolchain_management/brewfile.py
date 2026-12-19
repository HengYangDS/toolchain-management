"""The catalog as Brewfiles that `brew bundle` reads, printed for a rebuild."""

import json

from toolchain_management.catalog import Catalog
from toolchain_management.channels.uv import file_requirement
from toolchain_management.requirements import expand_file_urls

HEADER = "# Exported from the catalog by `toolchain export`; edit the catalog's tools.toml instead."
UV_NOTE = "# uv tools are exported apart: `toolchain export brewfile-uv`."
UV_HEADER = [
    HEADER,
    "# uv tool recovery list: `brew bundle install --file=<this file>` restores these tools.",
    "# `brew bundle check` does not recognise pinned or local-path lines and reports them as",
    "# missing; compare the host with `toolchain reconcile` instead.",
    "# Local-wheel `with:` requirements keep the PEP 508 form uv accepts (Homebrew/brew#25028).",
]


def quote(text: str) -> str:
    """A Ruby double-quoted string for a static value: `#` is escaped so it never interpolates."""
    return '"' + json.dumps(text, ensure_ascii=False)[1:-1].replace("#", "\\#") + '"'


def comments(entry: dict) -> list[str]:
    return [f"# {entry[field]}" for field in ("desc", "note") if entry.get(field)]


def options(entry: dict, flags: tuple[str, ...]) -> str:
    return "".join(f", {flag}: true" for flag in flags if entry.get(flag))


def tap(entry: dict) -> str:
    url = f", {quote(entry['url'])}" if entry.get("url") else ""
    return f"tap {quote(entry['name'])}{url}{options(entry, ('trusted',))}"


def formula(entry: dict) -> list[str]:
    service = ", restart_service: :changed" if entry.get("restart_service") == "changed" else ""
    line = f"brew {quote(entry['name'])}{service}{options(entry, ('pin', 'link', 'trusted'))}"
    return comments(entry) + [line]


def cask(entry: dict) -> list[str]:
    args = entry.get("args")
    rendered = ", ".join(f"{key}: {quote(value)}" for key, value in (args or {}).items())
    suffix = options(entry, ("trusted",)) + (f", args: {{ {rendered} }}" if args else "")
    return comments(entry) + [f"cask {quote(entry['name'])}{suffix}"]


def brewfile(catalog: Catalog) -> str:
    lines = [HEADER]
    lines += [tap(entry) for entry in catalog.entries("tap")]
    for entry in catalog.entries("formula"):
        lines += formula(entry)
    for entry in catalog.entries("cask"):
        lines += cask(entry)
    lines += [f"mas {quote(entry['name'])}, id: {entry['id']}" for entry in catalog.entries("mas")]
    lines.append(UV_NOTE)
    lines += [f"go {quote(entry['name'])}" for entry in catalog.entries("go")]
    for entry in catalog.entries("npm"):
        lines += comments(entry) + [f"npm {quote(entry['name'])}"]
    return "\n".join(lines) + "\n"


def uv_line(entry: dict, catalog: Catalog) -> str:
    line = "uv " + quote(file_requirement(entry, catalog.root))
    if entry.get("with"):
        requirements = [quote(expand_file_urls(item, catalog.root)) for item in entry["with"]]
        line += ", with: [" + ", ".join(requirements) + "]"
    return line


def brewfile_uv(catalog: Catalog) -> str:
    return (
        "\n".join(UV_HEADER + [uv_line(entry, catalog) for entry in catalog.entries("uv")]) + "\n"
    )
