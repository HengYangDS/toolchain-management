#!/usr/bin/env python3
"""Desired host software manifest: generate Brewfile files and reconcile with the live host.

tools.toml is the single source of truth for the declared software on this host:
Homebrew taps, formulae and casks, Mac App Store apps, Go tools, npm globals,
uv tools, pnpm globals and mise global tools.

  generate          write Brewfile and Brewfile.uv from tools.toml
  generate --check  compare only; exit 1 when a generated file differs or is missing,
                    2 when one cannot be read
  reconcile         read the live host and report declared but not installed,
                    installed but not declared, and declared entries that differ
                    (uv main requirement, extras and with: requirements; mise
                    versions and requests); it changes nothing. The report is in
                    Chinese; --json prints JSON.

Exit codes: generate 0 written, or 0/1 with --check; reconcile 0 every channel
agrees, 1 a difference or a channel read failure; 2 usage error, unreadable
tools.toml or unreadable generated file.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import unquote

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST_PATH = os.path.join(REPO, "tools.toml")

CHANNELS = ("tap", "formula", "cask", "mas", "go", "npm", "uv", "pnpm", "mise")
KEYS = {"tap": "taps", "formula": "formulae", "cask": "casks", "mas": "mas", "go": "go",
        "npm": "npm", "uv": "uv", "pnpm": "pnpm", "mise": "mise"}
LABELS = {"tap": "Homebrew taps", "formula": "Homebrew formulae", "cask": "Homebrew casks",
          "mas": "Mac App Store apps", "go": "Go tools", "npm": "npm globals", "uv": "uv tools",
          "pnpm": "pnpm globals", "mise": "mise global tools"}

FILE_URL = re.compile(r"file://(?!/)([^\s]*)")
ABS_FILE_URL = re.compile(r"file://(/[^\s]*)")
SPEC = re.compile(r"^==[0-9][0-9A-Za-z.+!_-]*$")
UV_NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?")
REQUIREMENT = re.compile(r"([A-Za-z0-9][A-Za-z0-9_.-]*)(?:\[([^\]]*)\])?")


def normalize_name(name):
    """PEP 503 name: lowercase, runs of - _ . become one -."""
    return re.sub(r"[-_.]+", "-", name).lower()


def expand_path(ref, repo=None):
    """Resolve a repo-relative or ~/ path against the given checkout or this one."""
    if ref.startswith("~/"):
        return os.path.join(os.path.expanduser("~"), ref[2:])
    base = REPO if repo is None else repo
    return os.path.normpath(ref if os.path.isabs(ref) else os.path.join(base, ref))


def file_url(path):
    """An absolute filesystem path as a percent-encoded file:// URL."""
    return Path(path).as_uri()


def expand_file_urls(text, repo=None):
    """Expand repo-relative or ~/ file:// references to absolute file URLs."""
    return FILE_URL.sub(lambda m: file_url(os.path.abspath(expand_path(m.group(1), repo))), text)

FIELDS = {
    "taps": {"name": str, "url": str, "trusted": bool},
    "formulae": {"name": str, "desc": str, "note": str, "restart_service": str, "pin": bool, "link": bool,
                 "trusted": bool},
    "casks": {"name": str, "desc": str, "note": str, "trusted": bool, "args": dict},
    "mas": {"name": str, "id": int},
    "go": {"name": str},
    "npm": {"name": str, "desc": str, "note": str},
    "uv": {"name": str, "extras": list, "with": list, "spec": str, "path": str},
    "pnpm": {"name": str},
    "mise": {"name": str, "version": str},
}

GENERATED = "# Generated from tools.toml by libexec/tools-manifest.py; edit tools.toml and run generate."
UV_NOTE = [
    "# uv tools are declared in tools.toml and generated into Brewfile.uv, not here:",
    "# `uv tool list --outdated` reads the receipts under ~/Library/Application Support/uv/tools/.",
    "# `brew bundle check` counts transitive-dependency drift inside each tool environment as",
    '# "needs upgrade" and cannot round-trip `with:` local wheels, so it reported every tool as',
    "# outdated (12-14). `brew bundle dump --uv` would write these lines again if wanted.",
]
# Brewfile.uv is Ruby too: uv_file_url percent-encodes a path into a file:// URL (same bytes as
# Path.as_uri) when brew bundle reads the file. A local variable survives the single instance_eval.
UV_HELPER = ('uv_file_url = ->(path) { "file://" + path.gsub(/[^A-Za-z0-9\\-._~\\/]/) '
             '{ |c| c.bytes.map { |b| "%%%02X" % b }.join } }')
UV_HEADER = [
    GENERATED,
    "# uv tool recovery list for a fresh host: `brew bundle install --file=Brewfile.uv` restores these tools.",
    "# uv owns the receipts under ~/Library/Application Support/uv/tools/; `uv tool list --outdated` lists upgrades.",
    "# `brew bundle check` does not recognise pinned (`==version`) or local-path lines and reports them",
    "# as missing; compare this host with `python3.14 -I libexec/tools-manifest.py reconcile` instead.",
    "# Repo-relative paths resolve from this file's directory and ~/ paths from $HOME when read.",
    UV_HELPER,
    "# Local-wheel `with:` requirements are kept in the PEP 508 form uv accepts (Homebrew/brew#25028).",
]


def validate(raw, repo=None):
    """Check the parsed tools.toml and return it with every channel present, in file order."""
    if not isinstance(raw, dict):
        raise ValueError("tools.toml must be a table")
    unknown = set(raw) - set(FIELDS)
    if unknown:
        raise ValueError(f"unknown top-level key(s): {', '.join(sorted(unknown))}")
    manifest = {}
    for key, fields in FIELDS.items():
        entries = raw.get(key, [])
        if not isinstance(entries, list):
            raise ValueError(f"{key} must be a list of tables")
        seen, clean = set(), []
        for entry in entries:
            if not isinstance(entry, dict):
                raise ValueError(f"{key} entries must be tables")
            bad = set(entry) - set(fields)
            if bad:
                raise ValueError(f"unknown field(s) in {key}: {', '.join(sorted(bad))}")
            name = entry.get("name")
            if not isinstance(name, str) or not name:
                raise ValueError(f"every {key} entry needs a string name")
            for field, kind in fields.items():
                if field not in entry:
                    continue
                value = entry[field]
                if kind is int and isinstance(value, bool):
                    raise ValueError(f"{key} {name}: id must be an integer")
                if not isinstance(value, kind):
                    raise ValueError(f"{key} {name}: {field} must be {kind.__name__}")
                if isinstance(value, str) and "\n" in value:
                    raise ValueError(f"{key} {name}: {field} must be one line")
            if key == "mas" and "id" not in entry:
                raise ValueError(f"mas {name}: id is required")
            if key == "mise" and not entry.get("version"):
                raise ValueError(f"mise {name}: version is required")
            if key == "formulae" and "restart_service" in entry and entry["restart_service"] != "changed":
                raise ValueError(f'formulae {name}: restart_service must be "changed"')
            if key == "uv":
                if "[" in name or "]" in name:
                    raise ValueError(f"uv {name}: put extras in extras, not in the name")
                if not UV_NAME.fullmatch(name):
                    raise ValueError(f"uv {name}: expected a project name without a version or source")
                if name != normalize_name(name):
                    raise ValueError(f"uv {name}: name must be PEP 503 normalized, as {normalize_name(name)}")
                if "spec" in entry and "path" in entry:
                    raise ValueError(f"uv {name}: give spec or path, not both")
                if "spec" in entry and not SPEC.match(entry["spec"]):
                    raise ValueError(f"uv {name}: spec must be one exact version pin such as ==1.2.3")
                for field in ("extras", "with"):
                    if field in entry and not all(isinstance(v, str) and v for v in entry[field]):
                        raise ValueError(f"uv {name}: {field} must be a list of non-empty strings")
                if "path" in entry and not entry["path"].strip():
                    raise ValueError(f"uv {name}: path must not be empty")
                refs = [("path", entry["path"])] if "path" in entry else []
                refs += [("with", m.group(1)) for item in entry.get("with", []) for m in FILE_URL.finditer(item)]
                refs += [("with", unquote(m.group(1))) for item in entry.get("with", [])
                         for m in ABS_FILE_URL.finditer(item)]
                for field, ref in refs:
                    if not ref:
                        raise ValueError(f"uv {name}: {field} has an empty file:// reference")
                    if not os.path.exists(expand_path(ref, repo)):
                        raise ValueError(f"uv {name}: {field} refers to missing file {ref}")
            if key == "casks" and "args" in entry:
                if not all(isinstance(k, str) and isinstance(v, str) for k, v in entry["args"].items()):
                    raise ValueError(f"casks {name}: args must map strings to strings")
                if not all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k) for k in entry["args"]):
                    raise ValueError(f"casks {name}: args keys must be Ruby identifiers")
            if name in seen:
                raise ValueError(f"duplicate name {name!r} in {key}")
            seen.add(name)
            clean.append(dict(entry))
        manifest[key] = clean
    return manifest


def ruby_literal(text):
    """Body of a Ruby double-quoted string for a static value: escape # so it never interpolates."""
    return json.dumps(text, ensure_ascii=False)[1:-1].replace("#", "\\#")


def quote(text):
    return '"' + ruby_literal(text) + '"'


def ruby_string(parts):
    """A Ruby double-quoted string from literal text and ("ref", path) file references.

    A repo-relative reference becomes File.join(__dir__, ...) and a ~/ one
    File.join(Dir.home, ...), encoded by UV_HELPER, so Brewfile.uv is the same in every
    checkout and resolves where brew bundle reads it. Absolute paths stay literal.
    """
    out = ['"']
    for part in parts:
        if isinstance(part, str):
            out.append(ruby_literal(part))
            continue
        ref = part[1]
        if os.path.isabs(ref):
            out.append(ruby_literal(file_url(os.path.normpath(ref))))
        else:
            base, rel = ("Dir.home", ref[2:]) if ref.startswith("~/") else ("__dir__", ref)
            out.append("#{uv_file_url.(File.join(" + base + ", " + json.dumps(rel, ensure_ascii=False) + "))}")
    return "".join(out) + '"'


def requirement_parts(text):
    """Split a requirement into literal text and ("ref", path) for its relative file:// references."""
    parts, pos = [], 0
    for match in FILE_URL.finditer(text):
        parts.append(text[pos:match.start()])
        parts.append(("ref", match.group(1)))
        pos = match.end()
    parts.append(text[pos:])
    return parts


def comments(entry):
    return [f"# {entry[field]}" for field in ("desc", "note") if entry.get(field)]


def render_tap(entry):
    parts = [quote(entry["name"])]
    if entry.get("url"):
        parts.append(quote(entry["url"]))
    if entry.get("trusted"):
        parts.append("trusted: true")
    return "tap " + ", ".join(parts)


def render_formula(entry):
    options = []
    if entry.get("restart_service") == "changed":
        options.append("restart_service: :changed")
    if entry.get("pin"):
        options.append("pin: true")
    if entry.get("link"):
        options.append("link: true")
    if entry.get("trusted"):
        options.append("trusted: true")
    return comments(entry) + ["brew " + quote(entry["name"]) + "".join(", " + o for o in options)]


def render_cask(entry):
    options = []
    if entry.get("trusted"):
        options.append("trusted: true")
    if entry.get("args"):
        options.append("args: { " + ", ".join(f"{k}: {quote(v)}" for k, v in entry["args"].items()) + " }")
    return comments(entry) + ["cask " + quote(entry["name"]) + "".join(", " + o for o in options)]


def render_mas(entry):
    return f'mas {quote(entry["name"])}, id: {entry["id"]}'


def render_go(entry):
    return "go " + quote(entry["name"])


def render_npm(entry):
    return comments(entry) + ["npm " + quote(entry["name"])]


def render_uv(entry):
    name = entry["name"] + ("[" + ",".join(entry["extras"]) + "]" if entry.get("extras") else "")
    if entry.get("path"):
        requirement = ruby_string([name + " @ ", ("ref", entry["path"])])
    else:
        requirement = quote(name + entry.get("spec", ""))
    line = "uv " + requirement
    if entry.get("with"):
        line += ", with: [" + ", ".join(ruby_string(requirement_parts(w)) for w in entry["with"]) + "]"
    return line


def render_brewfile(manifest):
    lines = [GENERATED]
    lines += [render_tap(e) for e in manifest.get("taps", [])]
    for entry in manifest.get("formulae", []):
        lines += render_formula(entry)
    for entry in manifest.get("casks", []):
        lines += render_cask(entry)
    lines += [render_mas(e) for e in manifest.get("mas", [])]
    lines += UV_NOTE
    lines += [render_go(e) for e in manifest.get("go", [])]
    for entry in manifest.get("npm", []):
        lines += render_npm(entry)
    return "\n".join(lines) + "\n"


def render_brewfile_uv(manifest):
    return "\n".join(UV_HEADER + [render_uv(e) for e in manifest.get("uv", [])]) + "\n"


def load_manifest(path=None):
    with open(MANIFEST_PATH if path is None else path, "rb") as handle:
        return validate(tomllib.load(handle))


def generated_files(manifest, repo=None):
    repo = REPO if repo is None else repo
    return {os.path.join(repo, "Brewfile"): render_brewfile(manifest),
            os.path.join(repo, "Brewfile.uv"): render_brewfile_uv(manifest)}


def check_generated(manifest, repo=None):
    """Return each generated file that is stale, mapped to 'missing' or 'differs'."""
    stale = {}
    for path, text in generated_files(manifest, repo).items():
        try:
            with open(path, encoding="utf-8") as handle:
                current = handle.read()
        except FileNotFoundError:
            stale[path] = "missing"
            continue
        if current != text:
            stale[path] = "differs"
    return stale


def write_generated(manifest, repo=None):
    for path, text in generated_files(manifest, repo).items():
        mode = os.stat(path).st_mode & 0o777 if os.path.exists(path) else 0o644
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".tmp-")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(text)
            os.chmod(tmp, mode)
            os.replace(tmp, path)
        except BaseException:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise


TIMEOUT = 120
BREW_ENV = {"HOMEBREW_NO_AUTO_UPDATE": "1", "HOMEBREW_NO_ENV_HINTS": "1"}


def run(cmd, timeout=TIMEOUT, env=None):
    """Run one read-only command with closed stdin and a deadline; return (code, out, err)."""
    try:
        done = subprocess.run(cmd, check=False, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                              timeout=timeout, env={**os.environ, **(env or {})})
    except subprocess.TimeoutExpired:
        return 124, "", f"timed out after {timeout} s"
    except OSError as error:
        return 127, "", str(error)
    return done.returncode, done.stdout, done.stderr


def short(name):
    return name.rsplit("/", 1)[-1]


def compare(declared, installed, mismatches=()):
    declared_set, installed_set = set(declared), set(installed)
    return {"declared": len(declared), "installed": len(installed),
            "missing": sorted(declared_set - installed_set),
            "undeclared": sorted(installed_set - declared_set),
            "mismatch": list(mismatches), "error": None}


def check_taps(entries, run=run):
    code, out, err = run(["brew", "tap"], TIMEOUT, BREW_ENV)
    if code:
        raise RuntimeError(err.strip() or f"brew tap exited {code}")
    installed = [line.strip() for line in out.splitlines() if line.strip()]
    return compare([e["name"] for e in entries], installed)


def check_formulae(entries, run=run):
    code, out, err = run(["brew", "info", "--json=v2", "--installed"], TIMEOUT, BREW_ENV)
    if code:
        raise RuntimeError(err.strip() or f"brew info --installed exited {code}")
    installed, requested = set(), set()
    for record in json.loads(out or "{}").get("formulae", []):
        name = short(record.get("full_name") or record["name"])
        installed.add(name)
        if any(item.get("installed_on_request") for item in record.get("installed", [])):
            requested.add(name)
    declared = [short(e["name"]) for e in entries]
    declared_set = set(declared)
    # installed_on_request is what `brew bundle dump` writes, including non-leaves such as rust.
    return {"declared": len(declared), "installed": len(installed), "requested": len(requested),
            "missing": sorted(declared_set - installed), "undeclared": sorted(requested - declared_set),
            "mismatch": [], "error": None}


def check_casks(entries, run=run):
    code, out, err = run(["brew", "list", "--cask"], TIMEOUT, BREW_ENV)
    if code:
        raise RuntimeError(err.strip() or f"brew list --cask exited {code}")
    installed = [short(line.strip()) for line in out.splitlines() if line.strip()]
    return compare([short(e["name"]) for e in entries], installed)


MAS_LINE = re.compile(r"^\s*(\d+)\s+(.*?)\s+\(([^)]+)\)\s*$")


def check_mas(entries, run=run):
    code, out, err = run(["mas", "list"], TIMEOUT)
    if code:
        raise RuntimeError(err.strip() or f"mas list exited {code}")
    installed = {}
    for line in out.splitlines():
        match = MAS_LINE.match(line)
        if match:
            installed[match[1]] = match[2]
    declared = {str(e["id"]): e["name"] for e in entries}
    missing = sorted(f"{name} ({key})" for key, name in declared.items() if key not in installed)
    undeclared = sorted(f"{name} ({key})" for key, name in installed.items() if key not in declared)
    return {"declared": len(declared), "installed": len(installed), "missing": missing,
            "undeclared": undeclared, "mismatch": [], "error": None}


def check_go(entries, run=run):
    code, out, err = run(["go", "env", "GOBIN", "GOPATH"], 30)
    if code:
        raise RuntimeError(err.strip() or f"go env exited {code}")
    lines = out.splitlines()
    gobin = lines[0].strip() if lines else ""
    gopath = lines[1].strip().split(os.pathsep)[0] if len(lines) > 1 else ""
    folder = gobin or (os.path.join(gopath, "bin") if gopath else "")
    installed = sorted(os.listdir(folder)) if folder and os.path.isdir(folder) else []
    return compare([short(e["name"]) for e in entries], installed)


def check_npm(entries, run=run):
    code, path, err = run(["mise", "which", "npm"], 30)
    if code:
        raise RuntimeError(err.strip() or "mise which npm failed")
    code, out, err = run([path.strip(), "ls", "-g", "--depth=0", "--json"], TIMEOUT)
    try:
        data = json.loads(out or "{}")
    except json.JSONDecodeError:
        data = None
    # npm ls exits 1 for extraneous or missing packages and still prints the full list.
    if code and not (isinstance(data, dict) and "dependencies" in data):
        raise RuntimeError(err.strip() or f"npm ls exited {code}")
    if not isinstance(data, dict):
        raise RuntimeError("npm ls returned no JSON object")
    deps = data.get("dependencies", {})
    # npm itself ships with Homebrew node (D-92); it is not a global package to declare.
    installed = sorted(name for name, entry in deps.items()
                       if name != "npm" and not (isinstance(entry, dict) and entry.get("missing")))
    return compare([e["name"] for e in entries], installed)


UV_TOOL_LINE = re.compile(r"^(\S+) v(\S+)(?: \[required: (.*)\])?$")


def parse_uv_tools(text):
    tools = {}
    for line in text.splitlines():
        if not line.strip() or line.startswith("- "):
            continue
        match = UV_TOOL_LINE.match(line)
        if match:
            tools[match[1]] = match[2]
    return tools


def normalize_requirement(text):
    match = REQUIREMENT.match(text)
    if not match:
        return text
    normalized = normalize_name(match.group(1))
    if match.group(2) is not None:
        extras = sorted(part.strip() for part in match.group(2).split(",") if part.strip())
        normalized += "[" + ",".join(extras) + "]"
    rest = text[match.end():]
    if rest.lstrip().startswith("@"):
        return normalized + " @ " + rest.lstrip()[1:].strip()
    return normalized + re.sub(r"\s+", "", rest)


def requirement_text(requirement):
    text = normalize_name(requirement["name"])
    if requirement.get("extras"):
        text += "[" + ",".join(sorted(requirement["extras"])) + "]"
    if requirement.get("specifier"):
        text += requirement["specifier"]
    for field in ("path", "directory"):
        if requirement.get(field):
            text += " @ " + file_url(requirement[field])
    return text


def read_receipt(tool_dir, name):
    path = os.path.join(tool_dir, name, "uv-receipt.toml")
    if not os.path.isfile(path):
        return None
    with open(path, "rb") as handle:
        return tomllib.load(handle).get("tool", {}).get("requirements", [])


def check_uv(entries, run=run):
    code, out, err = run(["uv", "tool", "list", "--show-version-specifiers"], TIMEOUT)
    if code:
        raise RuntimeError(err.strip() or f"uv tool list exited {code}")
    installed = parse_uv_tools(out)
    code, out, err = run(["uv", "tool", "dir"], 30)
    if code:
        raise RuntimeError(err.strip() or "uv tool dir failed")
    tool_dir = out.strip()
    by_norm = {normalize_name(name): name for name in installed}
    mismatches = []
    for entry in entries:
        key = normalize_name(entry["name"])
        if key not in by_norm:
            continue
        requirements = read_receipt(tool_dir, by_norm[key]) if tool_dir else None
        if requirements is None:
            mismatches.append({"name": entry["name"], "declared": "receipt", "installed": "no uv-receipt.toml"})
            continue
        main = next((r for r in requirements if normalize_name(r.get("name", "")) == key), None)
        declared = {"name": entry["name"], "extras": entry.get("extras"), "specifier": entry.get("spec")}
        if entry.get("path"):
            declared["path"] = os.path.abspath(expand_path(entry["path"]))
        declared_main = requirement_text(declared)
        installed_main = requirement_text(main) if main else "missing"
        declared_with = sorted(normalize_requirement(expand_file_urls(w)) for w in entry.get("with", []))
        installed_with = sorted(requirement_text(r) for r in requirements
                                if normalize_name(r.get("name", "")) != key)
        declared_parts, installed_parts = [], []
        if declared_main != installed_main:
            declared_parts.append("requirement " + declared_main)
            installed_parts.append("requirement " + installed_main)
        if declared_with != installed_with:
            declared_parts.append("with " + json.dumps(declared_with, ensure_ascii=False))
            installed_parts.append("with " + json.dumps(installed_with, ensure_ascii=False))
        if declared_parts:
            mismatches.append({"name": entry["name"], "declared": "; ".join(declared_parts),
                               "installed": "; ".join(installed_parts)})
    base = compare([normalize_name(e["name"]) for e in entries], sorted(by_norm))
    base["mismatch"] = mismatches
    return base


def check_pnpm(entries, run=run):
    code, out, err = run(["pnpm", "ls", "-g", "--depth=0", "--json"], TIMEOUT)
    if code:
        raise RuntimeError(err.strip() or f"pnpm ls exited {code}")
    data = json.loads(out or "[]")
    blocks = data if isinstance(data, list) else [data]
    installed = sorted({name for block in blocks for name in (block.get("dependencies") or {})})
    return compare([e["name"] for e in entries], installed)


def check_mise(entries, run=run):
    code, out, err = run(["mise", "ls", "--global", "--json"], TIMEOUT)
    if code:
        raise RuntimeError(err.strip() or f"mise ls exited {code}")
    data = json.loads(out or "{}")
    mismatches = []
    for entry in entries:
        rows = [row for row in data.get(entry["name"], []) if row.get("installed", True)]
        if not rows:
            continue
        versions = sorted({str(row.get("version")) for row in rows})
        requested = sorted({str(row.get("requested_version")) for row in rows})
        declared = entry["version"]
        if declared == "latest":
            if requested != ["latest"]:
                mismatches.append({"name": entry["name"], "declared": declared,
                                   "installed": "requested " + ", ".join(requested)})
        elif declared not in versions:
            mismatches.append({"name": entry["name"], "declared": declared, "installed": ", ".join(versions)})
        elif requested != [declared]:
            mismatches.append({"name": entry["name"], "declared": declared,
                               "installed": "requested " + ", ".join(requested)})
    installed = sorted(name for name, rows in data.items() if any(row.get("installed", True) for row in rows))
    base = compare([e["name"] for e in entries], installed)
    base["mismatch"] = mismatches
    return base


READERS = {"tap": check_taps, "formula": check_formulae, "cask": check_casks, "mas": check_mas, "go": check_go,
           "npm": check_npm, "uv": check_uv, "pnpm": check_pnpm, "mise": check_mise}


def reconcile(manifest, channels=CHANNELS, readers=READERS, manifest_path="tools.toml"):
    results = {}
    for channel in channels:
        entries = manifest.get(KEYS[channel], [])
        try:
            results[channel] = readers[channel](entries)
        except Exception as error:  # noqa: BLE001 -- one channel failing must not hide the others
            results[channel] = {"declared": len(entries), "installed": None, "missing": [], "undeclared": [],
                                "mismatch": [], "error": str(error)}
    return {"generated_at": datetime.now(UTC).isoformat(timespec="seconds"), "manifest": manifest_path,
            "channels": results}


def has_differences(result):
    return any(r["error"] or r["missing"] or r["undeclared"] or r["mismatch"]
               for r in result["channels"].values())


def report(result):
    stamp = datetime.fromisoformat(result["generated_at"]).astimezone().strftime("%Y-%m-%d %H:%M")
    lines = [f"主机软件对账（期望态 {result['manifest']}） {stamp}"]
    agreeing = differing = 0
    for channel, r in result["channels"].items():
        label = LABELS[channel]
        if r["error"]:
            differing += 1
            lines.append(f"{label}：读取失败：{r['error']}")
            continue
        counts = f"声明 {r['declared']}，实装 {r['installed']}"
        if "requested" in r:
            counts += f"（按请求安装 {r['requested']}）"
        if not (r["missing"] or r["undeclared"] or r["mismatch"]):
            agreeing += 1
            lines.append(f"{label}：一致（{counts}）")
            continue
        differing += 1
        lines.append(f"{label}：{counts}")
        if r["missing"]:
            lines.append("  - 声明了没装：" + "、".join(r["missing"]))
        if r["undeclared"]:
            lines.append("  - 装了没声明：" + "、".join(r["undeclared"]))
        if r["mismatch"]:
            parts = [f"{m['name']}（声明 {m['declared']}，实装 {m['installed']}）" for m in r["mismatch"]]
            lines.append("  - 声明与实装不同：" + "；".join(parts))
    lines.append(f"结论：{agreeing} 个渠道一致，{differing} 个渠道有差异。" if differing
                 else f"结论：全部 {agreeing} 个渠道一致。")
    return "\n".join(lines)


def main(argv):
    parser = argparse.ArgumentParser(description="Generate Brewfile files from tools.toml and reconcile it with the live host")
    sub = parser.add_subparsers(dest="command", required=True)
    gen = sub.add_parser("generate", help="write Brewfile and Brewfile.uv from tools.toml")
    gen.add_argument("--check", action="store_true",
                     help="compare only; exit 1 when a file differs or is missing, 2 when it cannot be read")
    rec = sub.add_parser("reconcile", help="compare tools.toml with the live host; read-only")
    rec.add_argument("--json", action="store_true", help="print JSON instead of the Chinese report")
    rec.add_argument("--channel", action="append", choices=CHANNELS,
                     help="read only these channels (repeatable); all by default")
    args = parser.parse_args(argv)
    try:
        manifest = load_manifest(MANIFEST_PATH)
    except (OSError, ValueError, tomllib.TOMLDecodeError) as error:
        print(f"cannot read tools.toml: {error}", file=sys.stderr)
        return 2
    if args.command == "generate":
        if args.check:
            try:
                stale = check_generated(manifest)
            except (OSError, UnicodeDecodeError) as error:
                print(f"cannot read a generated file: {error}", file=sys.stderr)
                return 2
            for path, state in stale.items():
                if state == "missing":
                    print(f"{path} is missing; run generate")
                else:
                    print(f"{path} differs from tools.toml; run generate")
            return 1 if stale else 0
        write_generated(manifest)
        print("wrote Brewfile and Brewfile.uv from tools.toml")
        return 0
    result = reconcile(manifest, tuple(args.channel or CHANNELS), manifest_path=MANIFEST_PATH)
    print(json.dumps(result, ensure_ascii=False, indent=1) if args.json else report(result))
    return 1 if has_differences(result) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
