"""pnpm globals."""

import json

from toolchain_management.channels import compare
from toolchain_management.process import DEFAULT_TIMEOUT, Runner, checked


def reconcile(entries: tuple[dict, ...], run: Runner) -> dict:
    out = checked(
        run(["pnpm", "ls", "-g", "--depth=0", "--json"], DEFAULT_TIMEOUT, None), "pnpm ls"
    )
    data = json.loads(out or "[]")
    blocks = data if isinstance(data, list) else [data]
    installed = sorted({name for block in blocks for name in (block.get("dependencies") or {})})
    return compare([entry["name"] for entry in entries], installed)
