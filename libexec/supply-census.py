#!/usr/bin/env python3
"""Read-only census of what can be upgraded on this host.

One command for the four channels the daily upgrade pass covers, so that the
pass and its report read one result instead of restating the census:

  homebrew  `brew update`, then `brew outdated --json=v2` (formulae and casks);
            published is when the newest commit to the formula or cask file
            reached the tap on GitHub: the merge time of its pull request, or
            the commit time when it came without one. A commit's own time can
            be a day before its pull request is merged, so it is not used alone
  uv        `uv tool list --outdated`; published is the PyPI upload time of the
            newest version; holds are exact pins in the tool's receipt
  npm       `npm outdated -g --json` with the mise-pinned npm; published is the
            registry time of the newest version
  skills    `skills-manager-cli --json skills check --all`; published is not
            read (Skills Manager compares source revisions, not releases)

Every candidate carries the installed and newest versions, the publish time,
whether it has passed the declared age (`minimum_release_age` in mise's
settings, read on each run), whether the change is a major one, and what holds
it. It installs nothing and writes nothing; the one change it makes is
Homebrew's own metadata refresh, which `brew outdated` would otherwise do by
itself, so that the census never judges a stale list.

Exit codes: 0 every channel was read; 1 a channel failed (its error is in the
output); 2 a usage error.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tomllib
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

CHANNELS = ("homebrew", "uv", "npm", "skills")
TIMEOUTS = {"homebrew": 180, "uv": 180, "npm": 180, "skills": 900}
NET_TIMEOUT = 30
TAPS = {"homebrew/core": "Homebrew/homebrew-core", "homebrew/cask": "Homebrew/homebrew-cask"}


def run(cmd, timeout, env=None):
    """Run one command with closed stdin and a deadline; return (code, out, err)."""
    try:
        done = subprocess.run(cmd, check=False, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                              timeout=timeout, env={**os.environ, **(env or {})})
    except subprocess.TimeoutExpired:
        return 124, "", f"timed out after {timeout} s"
    except OSError as error:
        return 127, "", str(error)
    return done.returncode, done.stdout, done.stderr


def fetch_json(url):
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=NET_TIMEOUT) as response:
        return json.load(response)


def gh_json(path):
    code, out, err = run(["gh", "api", path], NET_TIMEOUT, {"GH_PROMPT_DISABLED": "1"})
    if code:
        raise RuntimeError(err.strip() or f"gh api exited {code}")
    return json.loads(out)


def parse_age(text):
    """'24h' or '3d' to hours; anything else is refused."""
    match = re.fullmatch(r"\s*(\d+)\s*([hd])\s*", text or "")
    if not match:
        raise ValueError(f"minimum_release_age {text!r} is not in hours or days")
    return int(match[1]) * (24 if match[2] == "d" else 1)


def parse_time(text):
    return datetime.fromisoformat(text) if text else None  # 3.11+ reads a trailing Z


def is_major(installed, latest):
    """A change of the first number, or of the second while the first is 0."""
    old, new = (re.findall(r"\d+", v or "") for v in (installed, latest))
    if not old or not new:
        return None
    if old[0] != new[0]:
        return True
    return old[0] == "0" and len(old) > 1 and len(new) > 1 and old[1] != new[1]


def candidate(channel, name, installed, latest, published=None, holds=(), note=None):
    return {"channel": channel, "name": name, "installed": installed, "latest": latest,
            "published": published, "major": is_major(installed, latest),
            "holds": list(holds), "note": note}


def judge(item, now, age_hours):
    """Add age_ok: passed the declared age, too young, or unknown."""
    published = parse_time(item["published"])
    item["age_ok"] = None if published is None else now - published >= timedelta(hours=age_hours)
    return item


def published_or_note(item, reader, *args):
    try:
        item["published"] = reader(*args)
    except Exception as error:  # noqa: BLE001 -- a registry miss leaves age_ok unknown, never a pass
        item["note"] = f"publish time not read: {error}"
    return item


def homebrew(run=run, gh=gh_json):
    env = {"HOMEBREW_NO_AUTO_UPDATE": "1", "HOMEBREW_NO_ENV_HINTS": "1"}
    code, _, err = run(["brew", "update", "--quiet"], TIMEOUTS["homebrew"], env)
    if code:  # a stale list would pass versions it has not seen as absent
        raise RuntimeError(err.strip() or f"brew update exited {code}")
    code, out, err = run(["brew", "outdated", "--json=v2"], TIMEOUTS["homebrew"], env)
    if code:
        raise RuntimeError(err.strip() or f"brew outdated exited {code}")
    outdated = json.loads(out)
    items, lookups = [], []
    for kind, flag, key in (("formulae", "--formula", "name"), ("casks", "--cask", "token")):
        entries = outdated.get(kind, [])
        if not entries:
            continue
        code, info, err = run(["brew", "info", "--json=v2", flag, *[e["name"] for e in entries]],
                              TIMEOUTS["homebrew"], env)
        sources = {}
        if code == 0:
            for record in json.loads(info).get(kind, []):
                # brew outdated names a third-party formula by its full name (tap/name).
                for name in {record[key], record.get(f"full_{key}") or record[key]}:
                    sources[name] = (record.get("tap"), record.get("ruby_source_path"))
        for entry in entries:
            holds = [f"brew pin at {entry.get('pinned_version') or entry['installed_versions'][-1]}"] \
                if entry.get("pinned") else []
            item = candidate("homebrew", entry["name"], entry["installed_versions"][-1],
                             entry["current_version"], holds=holds)
            item["kind"] = kind[:-1] if kind == "casks" else "formula"
            tap, path = sources.get(entry["name"], (None, None))
            if tap and path:
                lookups.append((item, tap_repo(tap), path))
            else:
                item["note"] = "publish time not read: no tap source path"
            items.append(item)
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda job: published_or_note(job[0], tap_arrival, gh, job[1], job[2]), lookups))
    return items


def tap_repo(tap):
    """homebrew/core to Homebrew/homebrew-core; owner/name to owner/homebrew-name, Homebrew's convention."""
    return TAPS.get(tap) or "{}/homebrew-{}".format(*tap.split("/", 1))


def tap_arrival(gh, repo, path):
    """When the newest commit to path reached the tap: its pull request's merge, else the commit itself."""
    commit = gh(f"repos/{repo}/commits?path={urllib.parse.quote(path)}&per_page=1")[0]
    merged = [pr["merged_at"] for pr in gh(f"repos/{repo}/commits/{commit['sha']}/pulls") if pr.get("merged_at")]
    return max(merged, key=parse_time) if merged else commit["commit"]["committer"]["date"]


UV_LINE = re.compile(r"^(\S+) v(\S+) \[latest: (\S+)\]")


def parse_uv_outdated(text):
    return [m.groups() for m in map(UV_LINE.match, text.splitlines()) if m]


def uv_holds(receipt_text, name):
    requirements = tomllib.loads(receipt_text).get("tool", {}).get("requirements", [])
    return [f"exact pin {r['specifier']}" for r in requirements
            if r.get("name") == name and str(r.get("specifier", "")).startswith("==")]


def uv(run=run, fetch=fetch_json):
    code, out, err = run(["uv", "tool", "list", "--outdated"], TIMEOUTS["uv"])
    if code:
        raise RuntimeError(err.strip() or f"uv tool list exited {code}")
    _, tool_dir, _ = run(["uv", "tool", "dir"], 30)
    items = []
    for name, installed, latest in parse_uv_outdated(out):
        holds = []
        receipt = os.path.join(tool_dir.strip(), name, "uv-receipt.toml")
        if os.path.isfile(receipt):
            with open(receipt, encoding="utf-8") as handle:
                holds = uv_holds(handle.read(), name)
        item = candidate("uv", name, installed, latest, holds=holds)
        items.append(published_or_note(item, pypi_upload_time, fetch, name, latest))
    return items


def npm(run=run, fetch=fetch_json):
    code, path, err = run(["mise", "which", "npm"], 30)
    if code:
        raise RuntimeError(err.strip() or "mise which npm failed")
    code, out, err = run([path.strip(), "outdated", "-g", "--json"], TIMEOUTS["npm"])
    if code not in (0, 1):  # npm outdated exits 1 when anything is outdated
        raise RuntimeError(err.strip() or f"npm outdated exited {code}")
    data = json.loads(out or "{}")
    if not isinstance(data, dict):
        raise RuntimeError("npm outdated returned no package map")
    error = data.get("error")
    # A package named "error" is an ordinary entry with current/latest fields; npm's own
    # error object carries code/summary/detail and none of those.
    if isinstance(error, dict) and not any(key in error for key in ("current", "latest", "wanted")):
        raise RuntimeError(f"npm outdated failed: {error.get('summary') or error.get('detail') or error.get('code') or error}")
    if isinstance(error, str) and len(data) == 1:
        raise RuntimeError(f"npm outdated failed: {error}")
    items = []
    for name, entry in sorted(data.items()):
        holds = ["ships with Homebrew node (D-92)"] if name == "npm" else []
        item = candidate("npm", name, entry.get("current"), entry.get("latest"), holds=holds)
        items.append(published_or_note(item, npm_publish_time, fetch, name, entry.get("latest")))
    return items


def pypi_upload_time(fetch, name, version):
    return min(u["upload_time_iso_8601"] for u in fetch(f"https://pypi.org/pypi/{name}/{version}/json")["urls"])


def npm_publish_time(fetch, name, version):
    return fetch(f"https://registry.npmjs.org/{urllib.parse.quote(name, safe='@')}")["time"][version]


def skills(run=run):
    code, out, err = run(["skills-manager-cli", "--json", "skills", "check", "--all"], TIMEOUTS["skills"])
    if code:
        raise RuntimeError(err.strip() or f"skills check exited {code}")
    items = []
    for entry in json.loads(out):
        if entry.get("skipped") or entry.get("update_status") == "up_to_date":
            continue
        items.append(candidate("skills", entry.get("name"), None, None,
                               note=f"{entry.get('update_status')}; source {entry.get('source_type')}"
                                    + (f"; {entry['last_check_error']}" if entry.get("last_check_error") else "")))
    return items


READERS = {"homebrew": homebrew, "uv": uv, "npm": npm, "skills": skills}


def census(channels, now, age_hours, readers=READERS):
    def read(name):
        try:
            return name, {"candidates": [judge(i, now, age_hours) for i in readers[name]()], "error": None}
        except Exception as error:  # noqa: BLE001 -- one channel failing must not hide the others
            return name, {"candidates": [], "error": str(error)}
    with ThreadPoolExecutor(max_workers=len(channels)) as pool:
        results = dict(pool.map(read, channels))
    return {"generated_at": now.isoformat(timespec="seconds"), "age_hours": age_hours,
            "channels": {name: results[name] for name in channels}}


def report(result):
    local = lambda t: parse_time(t).astimezone().strftime("%m-%d %H:%M") if t else "—"
    lines = [f"供应链普查 {local(result['generated_at'])}，年龄线 {result['age_hours']} 小时"]
    for name, channel in result["channels"].items():
        if channel["error"]:
            lines.append(f"{name}：读取失败：{channel['error']}")
            continue
        items = channel["candidates"]
        ready = sum(1 for i in items if i["age_ok"] and not i["holds"])
        lines.append(f"{name}：可升 {len(items)} 项，已满年龄且无钉住 {ready} 项")
        for i in items:
            flags = ["满" if i["age_ok"] else "未满" if i["age_ok"] is False else "时间未知"]
            flags += ["大版本"] if i["major"] else []
            flags += i["holds"]
            head = [i["name"]] + ([f"{i['installed']} → {i['latest']}", f"发布 {local(i['published'])}"]
                                  if i["latest"] else [])
            note = f"（{i['note']}）" if i["note"] else ""
            lines.append(f"  {' '.join(head)}；{'，'.join(flags)}{note}")
    return "\n".join(lines)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--report", action="store_true", help="print a Chinese summary instead of JSON")
    parser.add_argument("--channel", action="append", choices=CHANNELS,
                        help="read only these channels (repeatable); all by default")
    args = parser.parse_args(argv)
    code, out, err = run(["mise", "settings", "get", "minimum_release_age"], 30)
    if code:
        print(f"cannot read minimum_release_age: {err.strip()}", file=sys.stderr)
        return 1
    result = census(tuple(args.channel or CHANNELS), datetime.now(UTC), parse_age(out))
    print(report(result) if args.report else json.dumps(result, ensure_ascii=False, indent=1))
    return 1 if any(c["error"] for c in result["channels"].values()) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
