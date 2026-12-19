"""Shared test doubles: a fake command runner, uv receipts and catalogs written to a folder.

Nothing here touches the network or the host's package managers.
"""

import json
from collections.abc import Mapping
from pathlib import Path

from toolchain_management import catalog

POLICY = {
    "age": {"source": "mise:minimum_release_age"},
    "execution": {"actors": ["host-supply-chain"]},
    "unmanaged": [{"source": "Agent Skills", "owner": "the SKILLS session"}],
}


def runner(replies: Mapping[tuple, tuple[int, str, str]], calls: list | None = None):
    """A fake run(): the reply whose key is a prefix of the command; any other command fails."""

    def run(cmd, timeout, env=None):
        if calls is not None:
            calls.append(list(cmd))
        for prefix, reply in replies.items():
            if tuple(cmd[: len(prefix)]) == prefix:
                return reply
        raise AssertionError(f"unexpected command {cmd}")

    return run


def toml_value(value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ", ".join(toml_value(v) for v in value) + "]"
    if isinstance(value, dict):
        return "{ " + ", ".join(f'"{k}" = {toml_value(v)}' for k, v in value.items()) + " }"
    return str(value)


def receipt(tool_dir: Path, name: str, requirements: list[dict]) -> None:
    (tool_dir / name).mkdir(parents=True, exist_ok=True)
    text = "[tool]\nrequirements = " + toml_value(requirements) + "\n"
    (tool_dir / name / "uv-receipt.toml").write_text(text, encoding="utf-8")


def write_catalog(root: Path, tools: Mapping[str, list], policy: Mapping | None = None) -> Path:
    """tools.toml from {key: [entry, ...]} and policy.toml from a dict, in `root`."""
    root.mkdir(parents=True, exist_ok=True)
    lines = [f"{key} = {toml_value(entries)}" for key, entries in tools.items()]
    (root / "tools.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    policy = POLICY if policy is None else policy
    out = []
    for key, value in policy.items():
        if isinstance(value, list):
            for item in value:
                out.append(f"[[{key}]]")
                out += [f"{k} = {toml_value(v)}" for k, v in item.items()]
        else:
            out.append(f"[{key}]")
            out += [f"{k} = {toml_value(v)}" for k, v in value.items()]
    (root / "policy.toml").write_text("\n".join(out) + "\n", encoding="utf-8")
    return root


def load(root: Path, tools: Mapping[str, list], policy: Mapping | None = None) -> catalog.Catalog:
    return catalog.load(write_catalog(root, tools, policy))
