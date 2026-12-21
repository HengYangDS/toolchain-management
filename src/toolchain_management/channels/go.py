"""Go tools installed with `go install`, read from the folder they install into."""

import os
import re
from pathlib import Path

from toolchain_management.channels import compare, short
from toolchain_management.process import Fetcher, Runner, checked


def _folders(run: Runner) -> tuple[str, str]:
    lines = checked(run(["go", "env", "GOBIN", "GOPATH"], 30, None), "go env").splitlines()
    gobin = lines[0].strip() if lines else ""
    gopath = lines[1].strip().split(os.pathsep)[0] if len(lines) > 1 else ""
    return gobin, gopath


def bin_dir(run: Runner) -> str:
    gobin, gopath = _folders(run)
    return gobin or (str(Path(gopath) / "bin") if gopath else "")


def binary(folder: str, name: str) -> str:
    return str(Path(folder) / name.rsplit("/", 1)[-1]) if folder else ""


def reconcile(entries: tuple[dict, ...], run: Runner) -> dict:
    folder = bin_dir(run)
    path = Path(folder) if folder else None
    installed = sorted(p.name for p in path.iterdir()) if path and path.is_dir() else []
    return compare([short(entry["name"]) for entry in entries], installed)


def version(run: Runner, path: str) -> tuple[str, str] | None:
    """The module path and version the binary's build info records; None when it records none."""
    out = checked(run(["go", "version", "-m", path], 30, None), f"go version -m {path}")
    for line in out.splitlines():
        parts = line.strip().split("\t")
        if len(parts) >= 3 and parts[0] == "mod":
            return parts[1], parts[2]
    return None


def escape(path: str) -> str:
    """Go module proxy escaping: an upper-case letter becomes `!` and its lower-case form."""
    return re.sub(r"[A-Z]", lambda m: "!" + m.group(0).lower(), path)


def proxy(run: Runner) -> str:
    out = checked(run(["go", "env", "GOPROXY"], 30, None), "go env GOPROXY").strip()
    first = re.split(r"[,|]", out)[0].strip()
    if not first.startswith(("http://", "https://")):
        raise RuntimeError(f"GOPROXY {out!r} names no http proxy")
    return first.rstrip("/")


def latest(fetch: Fetcher, proxy_url: str, module: str) -> tuple[str, str | None]:
    data = fetch(f"{proxy_url}/{escape(module)}/@latest")
    if not isinstance(data, dict) or not data.get("Version"):
        raise RuntimeError(f"the module proxy names no latest version for {module}")
    return str(data["Version"]), data.get("Time")


def install_command(name: str, version: str) -> list[str]:
    return ["go", "install", f"{name}@{version}"]
