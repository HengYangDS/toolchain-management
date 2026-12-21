"""Running commands and reading JSON; the commands here are the interpreter itself."""

import io
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from support import runner

from toolchain_management import process


class Process(unittest.TestCase):
    def test_run_returns_output_and_closes_stdin(self):
        code, out, err = process.run(
            [sys.executable, "-c", "import sys; print(sys.stdin.read() == '')"], 30
        )
        self.assertEqual((code, out.strip(), err), (0, "True", ""))

    def test_run_passes_environment_and_reports_failures(self):
        code, out, _ = process.run(
            [sys.executable, "-c", "import os; print(os.environ['X_T'])"], 30, {"X_T": "y"}
        )
        self.assertEqual((code, out.strip()), (0, "y"))
        self.assertEqual(
            process.run([sys.executable, "-c", "import time; time.sleep(5)"], 1)[0], 124
        )
        self.assertEqual(process.run(["/no/such/command"], 5)[0], 127)

    def test_the_deadline_also_ends_what_the_command_started(self):
        with tempfile.TemporaryDirectory() as folder:
            pid_file = Path(folder) / "pid"
            script = (
                "import subprocess, sys, time; "
                "c = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)']); "
                f"open({str(pid_file)!r}, 'w').write(str(c.pid)); time.sleep(30)"
            )
            self.assertEqual(process.run([sys.executable, "-c", script], 2)[0], 124)
            grandchild = int(pid_file.read_text())
        for _ in range(40):
            try:
                os.kill(grandchild, 0)
            except ProcessLookupError:
                return
            time.sleep(0.05)
        self.fail(f"process {grandchild} outlived the deadline")

    def test_run_replaces_bytes_that_are_not_utf8(self):
        script = (
            "import sys; sys.stdout.buffer.write(b'a\\xffb'); sys.stderr.buffer.write(b'c\\xfe')"
        )
        code, out, err = process.run([sys.executable, "-c", script], 30)
        self.assertEqual((code, out, err), (0, "a\ufffdb", "c\ufffd"))

    def test_checked_raises_with_stderr_or_exit_code(self):
        self.assertEqual(process.checked((0, "out", ""), "x"), "out")
        with self.assertRaisesRegex(RuntimeError, "boom"):
            process.checked((1, "", "boom\n"), "x")
        with self.assertRaisesRegex(RuntimeError, "x exited 3"):
            process.checked((3, "", ""), "x")

    def test_gh_json_never_prompts(self):
        calls = []
        run = runner({("gh", "api"): (0, '{"a": 1}', "")}, calls)
        seen = {}

        def capture(cmd, timeout, env=None):
            seen["env"] = env
            return run(cmd, timeout, env)

        self.assertEqual(process.gh_json("repos/x", capture), {"a": 1})
        self.assertEqual(seen["env"], {"GH_PROMPT_DISABLED": "1"})
        self.assertEqual(calls, [["gh", "api", "repos/x"]])

    def test_fetch_json_reads_one_document(self):
        class Response(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        body = Response(json.dumps({"ok": True}).encode())
        with mock.patch("urllib.request.urlopen", return_value=body) as opened:
            self.assertEqual(process.fetch_json("https://example.invalid/x"), {"ok": True})
        self.assertEqual(opened.call_args.kwargs["timeout"], process.NET_TIMEOUT)


if __name__ == "__main__":
    unittest.main()
