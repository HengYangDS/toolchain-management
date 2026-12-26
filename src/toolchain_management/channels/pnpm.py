"""pnpm globals and the service a global may declare."""

import json
import os
import urllib.parse

from toolchain_management.channels import compare
from toolchain_management.process import DEFAULT_TIMEOUT, Fetcher, Runner, checked, parse_json

PNPM = "pnpm"


def listing(run: Runner) -> dict[str, dict]:
    """Each installed global's version and package folder, from pnpm's global list."""
    out = checked(run([PNPM, "ls", "-g", "--depth=0", "--json"], DEFAULT_TIMEOUT, None), "pnpm ls")
    data = parse_json(out or "[]", "pnpm ls")
    blocks = data if isinstance(data, list) else [data]
    found: dict[str, dict] = {}
    for block in blocks:
        for name, entry in (block.get("dependencies") or {}).items():
            if isinstance(entry, dict):
                found[name] = {
                    "version": str(entry.get("version")),
                    "path": str(entry.get("path") or ""),
                }
    return found


def installed(run: Runner) -> dict[str, str]:
    """Each installed global's version."""
    return {name: entry["version"] for name, entry in listing(run).items()}


def reconcile(entries: tuple[dict, ...], run: Runner) -> dict:
    return compare([entry["name"] for entry in entries], sorted(installed(run)))


def bin_dir(run: Runner) -> str:
    """pnpm's global bin folder, where the shims of its globals live."""
    return checked(run([PNPM, "bin", "-g"], 30, None), "pnpm bin -g").strip()


def stable(fetch: Fetcher, name: str) -> tuple[str, str | None]:
    """The registry's latest dist-tag version and its publish time; never a nightly or canary."""
    document = fetch(f"https://registry.npmjs.org/{urllib.parse.quote(name, safe='@')}")
    tags = document.get("dist-tags") if isinstance(document, dict) else None
    if not isinstance(tags, dict) or not isinstance(tags.get("latest"), str):
        raise RuntimeError(f"registry has no latest dist-tag for {name}")
    version = tags["latest"]
    times = document.get("time") if isinstance(document, dict) else None
    published = times.get(version) if isinstance(times, dict) else None
    return version, published if isinstance(published, str) else None


def upgrade_command(work: str, name: str, version: str) -> list[str]:
    """Install one exact version of a global, run from the owned work folder."""
    return [PNPM, "--dir", work, "add", "-g", f"{name}@{version}"]


def restart_command(label: str) -> list[str]:
    """Restart the LaunchAgent of a service."""
    return ["launchctl", "kickstart", "-k", f"gui/{os.getuid()}/{label}"]


def service_enabled(run: Runner, label: str) -> bool:
    """Whether a LaunchAgent is enabled: disabled only when launchctl lists it disabled."""
    code, out, err = run(["launchctl", "print-disabled", f"gui/{os.getuid()}"], 30, None)
    if code:
        raise RuntimeError(err.strip() or f"launchctl print-disabled exited {code}")
    for line in out.splitlines():
        name, sep, state = line.strip().partition("=>")
        if sep and name.strip().strip('"') == label:
            return state.strip() not in ("disabled", "true")
    return True


def tool_paths(bin_folder: str, package: str, name: str) -> list[str]:
    """The package folder and the global shim a running process of a global shows."""
    return [path for path in (package, f"{bin_folder}/{name}") if path]


def reported(stdout: str, field: str) -> str | None:
    """The string `field` of the last JSON object a command printed, if any."""
    lines = stdout.splitlines()
    decoder = json.JSONDecoder()
    for start in range(len(lines) - 1, -1, -1):
        if lines[start].strip() != "{":
            continue
        try:
            data, _ = decoder.raw_decode("\n".join(lines[start:]))
        except ValueError:
            continue
        value = data.get(field) if isinstance(data, dict) else None
        if isinstance(value, str):
            return value
    return None
