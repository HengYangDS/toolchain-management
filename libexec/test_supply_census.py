"""Tests for supply-census.py. Run with any Python 3.11 or later:
  python3 -I -m unittest discover -s <this folder> -p 'test_supply_census.py'
(-I keeps the user site out; the test loads the script by path itself.)

Each reader gets a fake command runner and a fake registry, so nothing here
touches the network or the host's package managers.
"""

import importlib.util
import json
import os
import tempfile
import unittest
from datetime import UTC, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location("supply_census", os.path.join(HERE, "supply-census.py"))
census = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(census)

NOW = datetime(2026, 12, 13, 0, 0, tzinfo=UTC)


def runner(replies):
    """A fake run(): the reply whose key is a prefix of the command."""
    def run(cmd, timeout, env=None):
        for prefix, reply in replies.items():
            if tuple(cmd[:len(prefix)]) == prefix:
                return reply
        raise AssertionError(f"unexpected command {cmd}")
    return run


class Pieces(unittest.TestCase):
    def test_age(self):
        self.assertEqual(census.parse_age("24h"), 24)
        self.assertEqual(census.parse_age("3d"), 72)
        with self.assertRaises(ValueError):
            census.parse_age("1w")

    def test_major(self):
        self.assertTrue(census.is_major("22.3.0", "23.0.0"))
        self.assertFalse(census.is_major("0.236.4", "0.236.5"))
        self.assertTrue(census.is_major("0.236.4", "0.237.0"))
        self.assertFalse(census.is_major("2.43.6", "2.43.7"))
        self.assertIsNone(census.is_major(None, "1.0"))

    def test_judge_unknown_time_never_passes(self):
        item = census.judge(census.candidate("uv", "x", "1", "2"), NOW, 24)
        self.assertIsNone(item["age_ok"])

    def test_judge_young_and_old(self):
        young = census.candidate("uv", "x", "1", "2", published="2026-12-12T12:00:00Z")
        old = census.candidate("uv", "x", "1", "2", published="2026-12-11T23:59:59Z")
        self.assertFalse(census.judge(young, NOW, 24)["age_ok"])
        self.assertTrue(census.judge(old, NOW, 24)["age_ok"])

    def test_uv_lines_and_pins(self):
        text = "arize-phoenix v22.3.0 [latest: 23.0.0]\n- phoenix\nrepowise v0.64.0 [latest: 0.64.1]\n"
        self.assertEqual(census.parse_uv_outdated(text),
                         [("arize-phoenix", "22.3.0", "23.0.0"), ("repowise", "0.64.0", "0.64.1")])
        receipt = '[tool]\nrequirements = [{ name = "repowise", extras = ["litellm"], specifier = "==0.64.0" }]\n'
        self.assertEqual(census.uv_holds(receipt, "repowise"), ["exact pin ==0.64.0"])
        self.assertEqual(census.uv_holds('[tool]\nrequirements = [{ name = "x" }]\n', "x"), [])


class Readers(unittest.TestCase):
    def test_homebrew_refreshes_then_takes_the_pull_request_merge_time(self):
        outdated = {"formulae": [{"name": "ffmpeg", "installed_versions": ["9.1"], "current_version": "9.2",
                                  "pinned": True, "pinned_version": "9.1"}], "casks": []}
        info = {"formulae": [{"name": "ffmpeg", "tap": "homebrew/core", "ruby_source_path": "Formula/f/ffmpeg.rb"}]}
        calls = []
        replies = runner({("brew", "update"): (0, "", ""), ("brew", "outdated"): (0, json.dumps(outdated), ""),
                          ("brew", "info"): (0, json.dumps(info), "")})
        run = lambda cmd, timeout, env=None: calls.append(cmd[:2]) or replies(cmd, timeout, env)
        def gh(path):
            if path.startswith("repos/Homebrew/homebrew-core/commits?path=Formula/f/ffmpeg.rb"):
                return [{"sha": "abc", "commit": {"committer": {"date": "2026-12-10T00:00:00Z"}}}]
            self.assertEqual(path, "repos/Homebrew/homebrew-core/commits/abc/pulls")
            return [{"merged_at": None}, {"merged_at": "2026-12-11T15:05:42Z"}]
        [item] = census.homebrew(run=run, gh=gh)
        self.assertEqual(calls[0], ["brew", "update"])
        self.assertEqual(item["holds"], ["brew pin at 9.1"])
        self.assertEqual(item["published"], "2026-12-11T15:05:42Z")

    def test_a_direct_push_to_a_third_party_tap_keeps_its_commit_time(self):
        outdated = {"formulae": [{"name": "multica-ai/tap/multica", "installed_versions": ["0.14.3"],
                                  "current_version": "0.15.0", "pinned": False}], "casks": []}
        info = {"formulae": [{"name": "multica", "full_name": "multica-ai/tap/multica",
                              "tap": "multica-ai/tap", "ruby_source_path": "Formula/multica.rb"}]}
        run = runner({("brew", "update"): (0, "", ""), ("brew", "outdated"): (0, json.dumps(outdated), ""),
                      ("brew", "info"): (0, json.dumps(info), "")})
        def gh(path):
            if path.startswith("repos/multica-ai/homebrew-tap/commits?path=Formula/multica.rb"):
                return [{"sha": "def", "commit": {"committer": {"date": "2026-12-11T01:00:00Z"}}}]
            return []
        [item] = census.homebrew(run=run, gh=gh)
        self.assertEqual(item["published"], "2026-12-11T01:00:00Z")
        self.assertIsNone(item["note"])

    def test_a_failed_refresh_fails_the_channel(self):
        run = runner({("brew", "update"): (1, "", "fatal: unable to access")})
        with self.assertRaisesRegex(RuntimeError, "unable to access"):
            census.homebrew(run=run, gh=lambda path: self.fail("nothing is read after a failed refresh"))

    def test_npm_bundled_npm_is_held_and_registry_miss_is_noted(self):
        outdated = {"npm": {"current": "11.21.3", "latest": "12.2.3"},
                    "context-mode": {"current": "2.2.12", "latest": "2.2.17"}}
        run = runner({("mise", "which"): (0, "/x/npm\n", ""), ("/x/npm",): (1, json.dumps(outdated), "")})
        def fetch(url):
            if url.endswith("/npm"):
                raise OSError("offline")
            return {"time": {"2.2.17": "2026-12-12T21:56:29.802Z"}}
        items = {i["name"]: i for i in census.npm(run=run, fetch=fetch)}
        self.assertEqual(items["npm"]["holds"], ["ships with Homebrew node (D-92)"])
        self.assertIn("offline", items["npm"]["note"])
        self.assertEqual(items["context-mode"]["published"], "2026-12-12T21:56:29.802Z")

    def test_npm_error_object_fails_the_channel(self):
        error = {"error": {"code": "E404", "summary": "request to registry failed"}}
        run = runner({("mise", "which"): (0, "/x/npm\n", ""), ("/x/npm",): (1, json.dumps(error), "")})
        with self.assertRaisesRegex(RuntimeError, "request to registry failed"):
            census.npm(run=run, fetch=lambda url: self.fail("registry not read"))

    def test_npm_string_error_fails_the_channel(self):
        run = runner({("mise", "which"): (0, "/x/npm\n", ""),
                      ("/x/npm",): (1, json.dumps({"error": "request failed"}), "")})
        with self.assertRaisesRegex(RuntimeError, "request failed"):
            census.npm(run=run, fetch=lambda url: self.fail("registry not read"))

    def test_npm_package_named_error_is_a_package(self):
        outdated = {"error": {"current": "1.0.0", "latest": "1.1.0"}}
        run = runner({("mise", "which"): (0, "/x/npm\n", ""), ("/x/npm",): (1, json.dumps(outdated), "")})
        fetch = lambda url: {"time": {"1.1.0": "2026-12-12T21:56:29.802Z"}}
        [item] = census.npm(run=run, fetch=fetch)
        self.assertEqual((item["name"], item["installed"], item["latest"]), ("error", "1.0.0", "1.1.0"))

    def test_uv_reads_receipt_from_tool_dir(self):
        with tempfile.TemporaryDirectory() as tools:
            os.makedirs(os.path.join(tools, "repowise"))
            with open(os.path.join(tools, "repowise", "uv-receipt.toml"), "w", encoding="utf-8") as handle:
                handle.write('[tool]\nrequirements = [{ name = "repowise", specifier = "==0.64.0" }]\n')
            run = runner({("uv", "tool", "list"): (0, "repowise v0.64.0 [latest: 0.64.1]\n", ""),
                          ("uv", "tool", "dir"): (0, tools + "\n", "")})
            fetch = lambda url: {"urls": [{"upload_time_iso_8601": "2026-12-11T14:27:45Z"}]}
            [item] = census.uv(run=run, fetch=fetch)
        self.assertEqual(item["holds"], ["exact pin ==0.64.0"])
        self.assertEqual(item["published"], "2026-12-11T14:27:45Z")

    def test_skills_keeps_only_what_is_not_current(self):
        rows = [{"name": "a", "update_status": "up_to_date"}, {"name": "b", "skipped": True},
                {"name": "c", "update_status": "update_available", "source_type": "git"}]
        run = runner({("skills-manager-cli",): (0, json.dumps(rows), "")})
        [item] = census.skills(run=run)
        self.assertEqual(item["name"], "c")
        self.assertIn("update_available", item["note"])

    def test_a_failing_channel_is_reported_not_raised(self):
        def broken():
            raise RuntimeError("brew outdated exited 1")
        result = census.census(("homebrew", "uv"), NOW, 24,
                               readers={"homebrew": broken, "uv": list})
        self.assertEqual(result["channels"]["homebrew"]["error"], "brew outdated exited 1")
        self.assertEqual(result["channels"]["uv"], {"candidates": [], "error": None})
        self.assertIn("homebrew：读取失败", census.report(result))


if __name__ == "__main__":
    unittest.main()
