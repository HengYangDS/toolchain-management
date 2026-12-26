"""Run one external command with a deadline and closed stdin, and read JSON over HTTPS."""

import json
import os
import signal
import subprocess
import urllib.request
from collections.abc import Callable, Mapping, Sequence

type Result = tuple[int, str, str]
type Runner = Callable[[Sequence[str], int, Mapping[str, str] | None], Result]
type Fetcher = Callable[[str], object]
type Poster = Callable[[str, object], object]

DEFAULT_TIMEOUT = 120
NET_TIMEOUT = 30
NO_PROMPT = {"GH_PROMPT_DISABLED": "1"}


def run(
    cmd: Sequence[str], timeout: int = DEFAULT_TIMEOUT, env: Mapping[str, str] | None = None
) -> Result:
    """Run one command; return its exit code, stdout and stderr, never raising for a failure.

    The command runs in its own process group, so its deadline also ends what it started
    (`brew update` starts git).
    """
    try:
        child = subprocess.Popen(
            list(cmd),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, **(env or {})},
            start_new_session=True,
        )
    except OSError as error:
        return 127, "", str(error)
    try:
        out, err = child.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(child.pid, signal.SIGKILL)
        child.communicate()
        return 124, "", f"timed out after {timeout} s"
    return child.returncode, out, err


def fetch_json(url: str) -> object:
    """GET one JSON document."""
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=NET_TIMEOUT) as response:
        return json.load(response)


def post_json(url: str, payload: object) -> object:
    """POST one JSON document and read the JSON reply."""
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=NET_TIMEOUT) as response:
        return json.load(response)


def fetch_status(url: str) -> int:
    """GET one URL and return its HTTP status, without reading the body."""
    with urllib.request.urlopen(url, timeout=NET_TIMEOUT) as response:
        return int(response.status)


def gh_json(path: str, runner: Runner = run) -> object:
    """One GitHub API read through the installed `gh`, which never prompts."""
    return json.loads(checked(runner(["gh", "api", path], NET_TIMEOUT, NO_PROMPT), "gh api"))


def parse_json(text: str, what: str) -> object:
    """Parse JSON a command printed; an invalid answer is a failed command, named."""
    try:
        return json.loads(text)
    except ValueError as error:
        raise RuntimeError(f"{what} returned invalid JSON: {error}") from error


def checked(result: Result, what: str) -> str:
    """Stdout of a command that must succeed; raise with its stderr or exit code otherwise."""
    code, out, err = result
    if code:
        raise RuntimeError(err.strip() or f"{what} exited {code}")
    return out
