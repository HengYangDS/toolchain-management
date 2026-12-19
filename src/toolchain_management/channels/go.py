"""Go tools installed with `go install`, read from the folder they install into."""

import os
from pathlib import Path

from toolchain_management.channels import compare, short
from toolchain_management.process import Runner, checked


def reconcile(entries: tuple[dict, ...], run: Runner) -> dict:
    lines = checked(run(["go", "env", "GOBIN", "GOPATH"], 30, None), "go env").splitlines()
    gobin = lines[0].strip() if lines else ""
    gopath = lines[1].strip().split(os.pathsep)[0] if len(lines) > 1 else ""
    folder = Path(gobin) if gobin else Path(gopath) / "bin" if gopath else None
    installed = sorted(p.name for p in folder.iterdir()) if folder and folder.is_dir() else []
    return compare([short(entry["name"]) for entry in entries], installed)
