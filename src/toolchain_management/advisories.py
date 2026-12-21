"""Advisories for the exact version a plan would install, from OSV."""

from toolchain_management.process import Poster

OSV = "https://api.osv.dev/v1/query"
# The OSV ecosystem each channel's packages belong to. mise tools name their own source.
ECOSYSTEMS = {"uv": "PyPI", "npm": "npm", "go": "Go"}


def query(channel: str, name: str, version: str, post: Poster) -> list[str]:
    """Advisory ids affecting one exact version of one package; a channel without an OSV
    ecosystem has none."""
    ecosystem = ECOSYSTEMS.get(channel)
    if ecosystem is None:
        return []
    reply = post(OSV, {"version": version, "package": {"name": name, "ecosystem": ecosystem}})
    vulns = reply.get("vulns", []) if isinstance(reply, dict) else []
    return sorted(str(v["id"]) for v in vulns if isinstance(v, dict) and "id" in v)
