"""Run one external command with a deadline and closed stdin, and read JSON over HTTPS."""

import json
import os
import subprocess
import urllib.request
from collections.abc import Callable, Mapping, Sequence

type Result = tuple[int, str, str]
type Runner = Callable[[Sequence[str], int, Mapping[str, str] | None], Result]
type Fetcher = Callable[[str], object]

DEFAULT_TIMEOUT = 120
NET_TIMEOUT = 30
NO_PROMPT = {"GH_PROMPT_DISABLED": "1"}


def run(
    cmd: Sequence[str], timeout: int = DEFAULT_TIMEOUT, env: Mapping[str, str] | None = None
) -> Result:
    """Run one command; return its exit code, stdout and stderr, never raising for a failure."""
    try:
        done = subprocess.run(
            list(cmd),
            check=False,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
            env={**os.environ, **(env or {})},
        )
    except subprocess.TimeoutExpired:
        return 124, "", f"timed out after {timeout} s"
    except OSError as error:
        return 127, "", str(error)
    return done.returncode, done.stdout, done.stderr


def fetch_json(url: str) -> object:
    """GET one JSON document."""
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=NET_TIMEOUT) as response:
        return json.load(response)


def gh_json(path: str, runner: Runner = run) -> object:
    """One GitHub API read through the installed `gh`, which never prompts."""
    return json.loads(checked(runner(["gh", "api", path], NET_TIMEOUT, NO_PROMPT), "gh api"))


def checked(result: Result, what: str) -> str:
    """Stdout of a command that must succeed; raise with its stderr or exit code otherwise."""
    code, out, err = result
    if code:
        raise RuntimeError(err.strip() or f"{what} exited {code}")
    return out
