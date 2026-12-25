"""uv tools, read from `uv tool list` and each tool's receipt."""

import json
import os
import re
import tomllib
from pathlib import Path

from toolchain_management.channels import candidate, catalog_holds, compare, published_or_note
from toolchain_management.plan import COMPILE_TIMEOUT, PlanError
from toolchain_management.process import DEFAULT_TIMEOUT, Fetcher, Runner, checked
from toolchain_management.requirements import (
    SPEC,
    expand_file_urls,
    file_url,
    normalize_name,
    normalize_requirement,
    requirement_text,
    resolve,
)

CENSUS_TIMEOUT = 180
TOOL_LINE = re.compile(r"^(\S+) v(\S+)(?: \[required: (.*)\])?$")
OUTDATED_LINE = re.compile(r"^(\S+) v(\S+) \[latest: (\S+)\]")


def tool_dir(run: Runner) -> Path:
    return Path(checked(run(["uv", "tool", "dir"], 30, None), "uv tool dir").strip())


def receipt_requirements(folder: Path, name: str) -> list[dict] | None:
    path = folder / name / "uv-receipt.toml"
    if not path.is_file():
        return None
    with path.open("rb") as handle:
        return tomllib.load(handle).get("tool", {}).get("requirements", [])


def parse_tools(text: str) -> dict[str, str]:
    tools = {}
    for line in text.splitlines():
        match = TOOL_LINE.match(line) if line.strip() and not line.startswith("- ") else None
        if match:
            tools[match[1]] = match[2]
    return tools


def reconcile(entries: tuple[dict, ...], base: Path, run: Runner) -> dict:
    """Declared tools against the installed ones and their receipts."""
    listing = checked(
        run(["uv", "tool", "list", "--show-version-specifiers"], DEFAULT_TIMEOUT, None),
        "uv tool list",
    )
    folder = tool_dir(run)
    by_norm = {normalize_name(name): name for name in parse_tools(listing)}
    mismatches = []
    for entry in entries:
        key = normalize_name(entry["name"])
        if key in by_norm:
            difference = _difference(entry, receipt_requirements(folder, by_norm[key]), base)
            if difference:
                mismatches.append(difference)
    result = compare([normalize_name(entry["name"]) for entry in entries], sorted(by_norm))
    result["mismatch"] = mismatches
    return result


def _difference(entry: dict, requirements: list[dict] | None, base: Path) -> dict | None:
    name = entry["name"]
    if requirements is None:
        return {"name": name, "declared": "receipt", "installed": "no uv-receipt.toml"}
    key = normalize_name(name)
    main = next((r for r in requirements if normalize_name(r.get("name", "")) == key), None)
    declared = {"name": name, "extras": entry.get("extras"), "specifier": entry.get("spec")}
    if entry.get("path"):
        declared["path"] = str(resolve(entry["path"], base))
    declared_main = requirement_text(declared)
    installed_main = requirement_text(main) if main else "missing"
    declared_with = sorted(
        normalize_requirement(expand_file_urls(w, base)) for w in entry.get("with", [])
    )
    installed_with = sorted(
        requirement_text(r) for r in requirements if normalize_name(r.get("name", "")) != key
    )
    declared_parts, installed_parts = [], []
    if declared_main != installed_main:
        declared_parts.append("requirement " + declared_main)
        installed_parts.append("requirement " + installed_main)
    if declared_with != installed_with:
        declared_parts.append("with " + json.dumps(declared_with, ensure_ascii=False))
        installed_parts.append("with " + json.dumps(installed_with, ensure_ascii=False))
    if not declared_parts:
        return None
    return {
        "name": name,
        "declared": "; ".join(declared_parts),
        "installed": "; ".join(installed_parts),
    }


def receipt_pins(requirements: list[dict], name: str) -> list[str]:
    """The exact `==` pins a receipt keeps on the tool itself."""
    return [
        f"exact pin {r['specifier']}"
        for r in requirements
        if r.get("name") == name and str(r.get("specifier", "")).startswith("==")
    ]


def census(entries: tuple[dict, ...], run: Runner, fetch: Fetcher) -> list[dict]:
    """Outdated tools with their PyPI upload time and holds."""
    folder = tool_dir(run)
    reasons = catalog_holds(entries, normalize_name)
    items = []
    for name, installed, latest in _outdated(run, "0h"):
        holds = receipt_pins(receipt_requirements(folder, name) or [], name)
        if normalize_name(name) in reasons:
            holds.append(reasons[normalize_name(name)])
        item = candidate("uv", name, installed, latest, holds)
        items.append(published_or_note(item, pypi_upload_time, fetch, name, latest))
    return items


def pypi_upload_time(fetch: Fetcher, name: str, version: str) -> str:
    document = fetch(f"https://pypi.org/pypi/{name}/{version}/json")
    return min(u["upload_time_iso_8601"] for u in document["urls"])  # type: ignore[index]


def file_requirement(entry: dict, base: Path) -> str:
    """The entry's main requirement as uv and `brew bundle` read it, with an absolute file URL."""
    name = entry["name"] + ("[" + ",".join(entry["extras"]) + "]" if entry.get("extras") else "")
    if entry.get("path"):
        return name + " @ " + file_url(resolve(entry["path"], base))
    return name + entry.get("spec", "")


# --- Plan, apply and rollback -------------------------------------------------------------


def receipt_path(folder: Path, name: str) -> Path:
    return folder / name / "uv-receipt.toml"


def receipt_python(tool: dict) -> str | None:
    """The receipt's python while usable: a request such as `3.12`, or an executable file."""
    path = tool.get("python")
    if not isinstance(path, str) or not path.strip():
        return None
    if not Path(path).is_absolute():
        return path
    if Path(path).is_file() and os.access(path, os.X_OK):
        return path
    return None


def dropped_python(tool: dict) -> str | None:
    """The receipt's recorded absolute python path when it is no longer usable."""
    path = tool.get("python")
    if isinstance(path, str) and Path(path).is_absolute() and receipt_python(tool) is None:
        return path
    return None


def installed(run: Runner) -> dict[str, str]:
    """Every installed tool's version, from `uv tool list`."""
    return parse_tools(checked(run(["uv", "tool", "list"], DEFAULT_TIMEOUT, None), "uv tool list"))


def _outdated(run: Runner, window: str) -> list[tuple[str, str, str]]:
    """Each outdated tool with its installed version and the newest one older than `window`."""
    # A receipt keeps the exclude-newer of its install, which would hide every later release.
    listing = checked(
        run(["uv", "tool", "list", "--outdated"], CENSUS_TIMEOUT, {"UV_EXCLUDE_NEWER": window}),
        "uv tool list --outdated",
    )
    matches = (OUTDATED_LINE.match(line) for line in listing.splitlines())
    return [(match[1], match[2], match[3]) for match in matches if match]


def outdated(run: Runner, window: str) -> dict[str, str]:
    """Each outdated tool mapped to its newest version older than the release age `window`."""
    return {name: latest for name, _, latest in _outdated(run, window)}


def freeze(run: Runner, python: str) -> list[str]:
    """The tool environment's exact pins, sorted, from `uv pip freeze`."""
    out = checked(
        run(["uv", "pip", "freeze", "--python", python], DEFAULT_TIMEOUT, None), "uv pip freeze"
    )
    return sorted(line.strip() for line in out.splitlines() if line.strip())


def pins_map(lines: list[str]) -> dict[str, str]:
    """`name==version` lines (anything else kept under its own text) by normalized name."""
    return {
        normalize_name(line.split("==", 1)[0]) if "==" in line else line: line for line in lines
    }


def tool_python(folder: Path, name: str) -> str:
    return str(folder / name / "bin" / "python")


def option_flags(options: dict, replace_newer: str | None = None) -> list[str]:
    """The native flags for a receipt's `[tool.options]`. With `replace_newer`, the receipt's
    exclude-newer keys are left out and that window is passed instead."""
    flags: list[str] = []
    for key, value in options.items():
        if key == "index-url":
            flags += ["--index-url", value]
        elif key == "index":
            for item in value:
                flags += ["--default-index" if item.get("default") else "--index", item["url"]]
        elif key == "keyring-provider":
            flags += ["--keyring-provider", value]
        elif key == "prerelease":
            flags += ["--prerelease", value]
        elif key == "prerelease-package":
            for name, strategy in value.items():
                flags += ["--prerelease-package", f"{name}={strategy}"]
        elif key == "exclude-newer":
            if replace_newer is None and "exclude-newer-span" not in options:
                flags += ["--exclude-newer", value]
        elif key == "exclude-newer-span":
            if replace_newer is None:
                flags += ["--exclude-newer", value]
        elif key == "exclude-newer-package":
            if replace_newer is None:
                for name, when in value.items():
                    flags += ["--exclude-newer-package", f"{name}={when}"]
        elif key == "no-build":
            if value:
                flags += ["--no-build"]
        elif key == "link-mode":
            flags += ["--link-mode", value]
        elif key == "find-links":
            for link in value:
                flags += ["--find-links", link]
        else:
            raise RuntimeError(f"uv receipt option {key!r} has no known flag")
    if replace_newer is not None:
        flags += ["--exclude-newer", replace_newer]
    return flags


def requirement_lines(requirements: list[dict]) -> list[str]:
    return [requirement_text(item) for item in requirements]


def requirement_args(requirements: list[str]) -> list[str]:
    """`uv tool install` takes one package; every further requirement goes with `--with`."""
    if not requirements:
        return []
    args = [requirements[0]]
    for requirement in requirements[1:]:
        args += ["--with", requirement]
    return args


def constraint_lines(requirements: list[dict]) -> list[str]:
    """The lines of a receipt's constraints or overrides, as a constraints file holds them."""
    return [requirement_text(item) for item in requirements]


def replay_command(
    tool: dict,
    options: dict,
    constraints: str | None,
    overrides: str | None,
    name: str | None = None,
) -> list[str]:
    """The `uv tool install --force` that replays a saved receipt, the tool's own requirement
    first."""
    requirements = list(tool.get("requirements", []))
    if name:
        key = normalize_name(name)
        requirements.sort(key=lambda item: normalize_name(item.get("name", "")) != key)
    cmd = [
        "uv",
        "tool",
        "install",
        "--force",
        *requirement_args(requirement_lines(requirements)),
    ]
    if constraints:
        cmd += ["--constraints", constraints]
    if overrides:
        cmd += ["--overrides", overrides]
    python = receipt_python(tool)
    if python:
        cmd += ["--python", python]
    return cmd + option_flags(options)


def upgrade_command(
    tool: dict,
    options: dict,
    name: str,
    main: str,
    constraints: str,
    overrides: str | None,
    window: str,
    moved: dict[str, str] | None = None,
) -> list[str]:
    """The install that moves one tool: its requirement pinned to the target, every other
    requirement unchanged unless `moved` pins it to a new version, the resolved closure passed
    as constraints."""
    key = normalize_name(name)
    moved = moved or {}
    items = sorted(
        tool.get("requirements", []),
        key=lambda item: normalize_name(item.get("name", "")) != key,
    )
    requirements = [
        main
        if normalize_name(item.get("name", "")) == key
        else moved.get(normalize_name(item.get("name", "")), requirement_text(item))
        for item in items
    ]
    cmd = [
        "uv",
        "tool",
        "install",
        "--force",
        *requirement_args(requirements),
        "--constraints",
        constraints,
    ]
    if overrides:
        cmd += ["--overrides", overrides]
    python = receipt_python(tool)
    if python:
        cmd += ["--python", python]
    return cmd + option_flags(options, replace_newer=window)


def compile_command(
    requirements_in: str,
    pins_out: str,
    moving: list[str],
    python: str,
    options: dict,
    window: str,
    overrides: str | None = None,
) -> list[str]:
    """Resolve the new pins from the previous ones, letting only `moving` packages change."""
    cmd = ["uv", "pip", "compile", requirements_in, "-o", pins_out]
    for package in moving:
        cmd += ["-P", package]
    if overrides:
        cmd += ["--overrides", overrides]
    cmd += ["--python", python]
    return cmd + option_flags(options, replace_newer=window)


def resolve_pins(
    run: Runner,
    work: Path,
    name: str,
    tool: dict,
    texts: list[str],
    moving: list[str],
    python: str,
    frozen: list[str],
    window: str,
) -> tuple[list[str], dict[str, str], str, str | None]:
    """Run `uv pip compile` on `texts` from the frozen pins, letting only `moving` change;
    returns the resolved pins, their map, the constraints file and the overrides file."""
    options = tool.get("options", {})
    overrides = tool.get("overrides")
    work.mkdir(parents=True, exist_ok=True)
    req_in = work / f"uv-{name}-requirements.in"
    pins_out = work / f"uv-{name}-pins.txt"
    overrides_out = work / f"uv-{name}-overrides.txt"
    req_in.write_text("\n".join(texts) + "\n", encoding="utf-8")
    pins_out.write_text("\n".join(frozen) + "\n", encoding="utf-8")
    if overrides:
        overrides_out.write_text("\n".join(constraint_lines(overrides)) + "\n", encoding="utf-8")
    cmd = compile_command(
        str(req_in),
        str(pins_out),
        moving,
        python,
        options,
        window,
        str(overrides_out) if overrides else None,
    )
    code, out, err = run(cmd, COMPILE_TIMEOUT, None)
    if code:
        raise PlanError(f"uv pip compile for {name} failed: {err.strip() or out.strip() or code}")
    pins = parse_pins(pins_out.read_text(encoding="utf-8"))
    return pins, pins_map(pins), str(pins_out), str(overrides_out) if overrides else None


def parse_pins(text: str) -> list[str]:
    """The requirement lines of a `uv pip compile` output, without its annotations."""
    pins = []
    for line in text.splitlines():
        stripped = line.split("#", 1)[0].strip()
        if stripped:
            pins.append(stripped)
    return sorted(pins)


def version(line: str | None) -> str | None:
    """The version of a pin line `name==version`, or the line when it holds no `==`."""
    if line is None:
        return None
    return line.split("==", 1)[1] if "==" in line else line


def catalog_followup(
    entry: dict,
    name: str,
    main: str,
    requirements: list[dict],
    main_at: int,
    moved_pins: dict[str, str],
    base: Path,
) -> dict | None:
    """The catalog `spec` and `with` to set when the catalog differs from the receipt an upgrade
    will write; None when the catalog already matches."""
    declared_main = requirement_text(
        {"name": name, "extras": entry.get("extras"), "specifier": entry.get("spec")}
    )
    declared_with = sorted(
        normalize_requirement(expand_file_urls(item, base)) for item in entry.get("with", [])
    )
    after_with = sorted(
        moved_pins.get(normalize_name(r.get("name", "")), requirement_text(r))
        for i, r in enumerate(requirements)
        if i != main_at
    )
    if declared_main == main and declared_with == after_with:
        return None
    rest = main[len(normalize_name(name)) :].split("]", 1)[-1].strip()
    return {
        "file": "catalog/tools.toml",
        "key": f"uv:{name}",
        "spec": rest if rest[:1] in ("<", ">", "=", "!", "~") else None,
        "with": after_with,
    }


def exact_pin(specifier: object) -> bool:
    """Whether a receipt specifier pins one exact version."""
    return isinstance(specifier, str) and bool(SPEC.match(specifier))


def main_requirement(name: str, entry: dict | None, target: str | None) -> str:
    """The tool's own requirement, extras kept, pinned to `target` when one is given."""
    extras = ""
    if entry and entry.get("extras"):
        extras = "[" + ",".join(sorted(entry["extras"])) + "]"
    return f"{normalize_name(name)}{extras}" + (f"=={target}" if target else "")
