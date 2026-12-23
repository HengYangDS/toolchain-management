"""The census: release age, holds, and each channel's upgrade reader."""

import json
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path

from support import receipt, runner

from toolchain_management import census
from toolchain_management.channels import candidate, homebrew, is_major, npm, uv

NOW = datetime(2026, 12, 13, 0, 0, tzinfo=UTC)


def brew(outdated: dict, info: dict, calls: list | None = None, update=(0, "", "")):
    replies = {
        ("brew", "update"): update,
        ("brew", "outdated"): (0, json.dumps(outdated), ""),
        ("brew", "info"): (0, json.dumps(info), ""),
    }
    return runner(replies, calls)


class Pieces(unittest.TestCase):
    def test_age(self):
        self.assertEqual(census.parse_age("24h"), 24)
        self.assertEqual(census.parse_age("3d"), 72)
        with self.assertRaises(ValueError):
            census.parse_age("1w")

    def test_read_age_follows_its_source(self):
        calls = []
        self.assertEqual(
            census.read_age(
                "mise:minimum_release_age", runner({("mise", "settings"): (0, "1d\n", "")}, calls)
            ),
            24,
        )
        self.assertEqual(calls, [["mise", "settings", "get", "minimum_release_age"]])
        with self.assertRaisesRegex(RuntimeError, "unknown setting"):
            census.read_age("mise:x", runner({("mise",): (1, "", "unknown setting")}))

    def test_major(self):
        self.assertTrue(is_major("22.3.0", "23.0.0"))
        self.assertFalse(is_major("0.236.4", "0.236.5"))
        self.assertTrue(is_major("0.236.4", "0.237.0"))
        self.assertFalse(is_major("2.43.6", "2.43.7"))
        self.assertIsNone(is_major(None, "1.0"))

    def test_judge_unknown_time_never_passes(self):
        item = census.judge(candidate("uv", "x", "1", "2"), NOW, 24)
        self.assertIsNone(item["age_ok"])
        self.assertFalse(census.ready(item))

    def test_judge_young_and_old(self):
        young = {**candidate("uv", "x", "1", "2"), "published": "2026-12-12T12:00:00Z"}
        old = {**candidate("uv", "x", "1", "2"), "published": "2026-12-11T23:59:59Z"}
        self.assertFalse(census.judge(young, NOW, 24)["age_ok"])
        self.assertTrue(census.ready(census.judge(old, NOW, 24)))
        self.assertFalse(census.ready({**old, "holds": ["kept"]}))


class Homebrew(unittest.TestCase):
    def test_refreshes_then_takes_the_pull_request_merge_time_and_both_holds(self):
        outdated = {
            "formulae": [
                {
                    "name": "ffmpeg",
                    "installed_versions": ["9.1"],
                    "current_version": "9.2",
                    "pinned": True,
                    "pinned_version": "9.1",
                }
            ],
            "casks": [],
        }
        info = {
            "formulae": [
                {
                    "name": "ffmpeg",
                    "tap": "homebrew/core",
                    "tap_git_head": "f00d",
                    "ruby_source_path": "Formula/f/ffmpeg.rb",
                }
            ]
        }
        calls = []

        def gh(path):
            if "commits?path=Formula/f/ffmpeg.rb" in path:
                self.assertTrue(path.endswith("&per_page=1&sha=f00d"), path)
                return [{"sha": "abc", "commit": {"committer": {"date": "2026-12-10T00:00:00Z"}}}]
            self.assertEqual(path, "repos/Homebrew/homebrew-core/commits/abc/pulls")
            return [{"merged_at": None}, {"merged_at": "2026-12-11T15:05:42Z"}]

        [item] = homebrew.census(
            ({"name": "ffmpeg", "hold": "kept at 9.1"},),
            (),
            brew(outdated, info, calls),
            gh,
            refresh=True,
        )
        self.assertEqual(calls[0][:2], ["brew", "update"])
        self.assertEqual(item["holds"], ["brew pin at 9.1", "kept at 9.1"])
        self.assertEqual((item["published"], item["kind"]), ("2026-12-11T15:05:42Z", "formula"))

    def test_without_refresh_brew_update_is_not_run(self):
        calls = []
        outdated = {
            "formulae": [],
            "casks": [{"name": "typora", "installed_versions": ["1"], "current_version": "2"}],
        }
        info = {
            "casks": [
                {"token": "typora", "tap": "homebrew/cask", "ruby_source_path": "Casks/t/typora.rb"}
            ]
        }

        def gh(path):
            commit = {"sha": "a", "commit": {"committer": {"date": "2026-12-01T00:00:00Z"}}}
            return [commit] if "?" in path else []

        [item] = homebrew.census((), (), brew(outdated, info, calls), gh, refresh=False)
        self.assertNotIn(["brew", "update"], [c[:2] for c in calls])
        self.assertEqual((item["kind"], item["published"]), ("cask", "2026-12-01T00:00:00Z"))

    def test_a_direct_push_to_a_third_party_tap_keeps_its_commit_time(self):
        outdated = {
            "formulae": [
                {
                    "name": "multica-ai/tap/multica",
                    "installed_versions": ["0.14.3"],
                    "current_version": "0.15.0",
                    "pinned": False,
                }
            ],
            "casks": [],
        }
        info = {
            "formulae": [
                {
                    "name": "multica",
                    "full_name": "multica-ai/tap/multica",
                    "tap": "multica-ai/tap",
                    "ruby_source_path": "Formula/multica.rb",
                }
            ]
        }

        def gh(path):
            if path.startswith("repos/multica-ai/homebrew-tap/commits?path=Formula/multica.rb"):
                return [{"sha": "def", "commit": {"committer": {"date": "2026-12-11T01:00:00Z"}}}]
            return []

        [item] = homebrew.census((), (), brew(outdated, info), gh, refresh=True)
        self.assertEqual(item["published"], "2026-12-11T01:00:00Z")
        self.assertIsNone(item["note"])

    def test_a_hold_applies_to_its_own_kind(self):
        def entry(name):
            return {"name": name, "installed_versions": ["1"], "current_version": "2"}

        outdated = {"formulae": [entry("docker")], "casks": [entry("docker")]}
        run = brew(outdated, {})
        casks = ({"name": "docker", "hold": "the app is kept"},)
        items = homebrew.census((), casks, run, lambda path: [], refresh=False)
        holds = {item["kind"]: item["holds"] for item in items}
        self.assertEqual(holds, {"formula": [], "cask": ["the app is kept"]})

    def test_a_failed_refresh_fails_the_channel(self):
        run = runner({("brew", "update"): (1, "", "fatal: unable to access")})
        with self.assertRaisesRegex(RuntimeError, "unable to access"):
            homebrew.census(
                (),
                (),
                run,
                lambda path: self.fail("nothing is read after a failed refresh"),
                refresh=True,
            )


class Npm(unittest.TestCase):
    def run_npm(self, outdated: dict, code: int = 1):
        return runner({("/x/npm",): (code, json.dumps(outdated), "")})

    def test_npm_itself_is_held_and_a_registry_miss_is_noted(self):
        outdated = {
            "npm": {"current": "11.21.3", "latest": "12.2.3"},
            "context-mode": {"current": "2.2.12", "latest": "2.2.17"},
            "kept": {"current": "1", "latest": "2"},
        }

        def fetch(url):
            if url.endswith("/npm"):
                raise OSError("offline")
            return {"time": {"2.2.17": "2026-12-12T21:56:29.802Z", "2": "2026-12-01T00:00:00Z"}}

        items = {
            i["name"]: i
            for i in npm.census(
                ({"name": "kept", "hold": "waits for a fix"},),
                "/x/npm",
                self.run_npm(outdated),
                fetch,
            )
        }
        self.assertEqual(items["npm"]["holds"], [npm.RUNTIME_HOLD])
        self.assertIn("offline", items["npm"]["note"])
        self.assertEqual(items["context-mode"]["published"], "2026-12-12T21:56:29.802Z")
        self.assertEqual(items["kept"]["holds"], ["waits for a fix"])

    def test_error_object_or_string_fails_the_channel(self):
        for body, message in (
            (
                {"error": {"code": "E404", "summary": "request to registry failed"}},
                "request to registry failed",
            ),
            ({"error": "request failed"}, "request failed"),
        ):
            with self.assertRaisesRegex(RuntimeError, message):
                npm.census(
                    (), "/x/npm", self.run_npm(body), lambda url: self.fail("registry not read")
                )
        with self.assertRaisesRegex(RuntimeError, "boom"):
            npm.census((), "/x/npm", runner({("/x/npm",): (2, "", "boom")}), lambda url: {})

    def test_the_newest_release_is_listed_whatever_npms_own_age_setting(self):
        """npm's min-release-age makes its latest an older release than a young installed one."""

        def run(cmd, timeout, env=None):
            filtered = (env or {}).get("npm_config_min_release_age") != "0"
            latest = "0.10.60" if filtered else "0.10.64"
            entry = {"current": "0.10.63", "latest": latest}
            return 1, json.dumps({"hyperframes": entry}), ""

        def fetch(url):
            return {"time": {"0.10.64": "2026-12-23T10:00:00Z"}}

        self.assertEqual([i["latest"] for i in npm.census((), "npm", run, fetch)], ["0.10.64"])
        self.assertEqual(npm.outdated("npm", run), {})

    def test_a_package_named_error_is_a_package(self):
        def fetch(url):
            return {"time": {"1.1.0": "2026-12-12T21:56:29.802Z"}}

        outdated = {"error": {"current": "1.0.0", "latest": "1.1.0"}}
        [item] = npm.census((), "/x/npm", self.run_npm(outdated), fetch)
        self.assertEqual(
            (item["name"], item["installed"], item["latest"]), ("error", "1.0.0", "1.1.0")
        )


class Uv(unittest.TestCase):
    def test_reads_lines_pins_and_holds(self):
        with tempfile.TemporaryDirectory() as tools:
            receipt(Path(tools), "repowise", [{"name": "repowise", "specifier": "==0.64.0"}])
            receipt(Path(tools), "arize-phoenix", [{"name": "arize-phoenix"}])
            listing = (
                "arize-phoenix v22.3.0 [latest: 23.0.0]\n- phoenix\n"
                "repowise v0.64.0 [latest: 0.64.1]\n"
            )
            run = runner(
                {
                    ("uv", "tool", "list"): (0, listing, ""),
                    ("uv", "tool", "dir"): (0, tools + "\n", ""),
                }
            )

            def fetch(url):
                times = ("2026-12-11T14:27:45Z", "2026-12-11T14:30:00Z")
                return {"urls": [{"upload_time_iso_8601": t} for t in times]}

            phoenix, repowise = uv.census(
                ({"name": "arize-phoenix", "hold": "major; read the notes first"},), run, fetch
            )
        self.assertEqual(
            (phoenix["holds"], phoenix["major"]), (["major; read the notes first"], True)
        )
        self.assertEqual(repowise["holds"], ["exact pin ==0.64.0"])
        self.assertEqual(repowise["published"], "2026-12-11T14:27:45Z")

    def test_no_receipt_cutoff_hides_a_newer_version(self):
        """uv applies a receipt's exclude-newer to the listing unless the environment sets one."""

        def run(cmd, timeout, env=None):
            if list(cmd) == ["uv", "tool", "dir"]:
                return 0, "/none\n", ""
            latest = {"0h": "0.9.3", "24h": "0.9.2"}.get((env or {}).get("UV_EXCLUDE_NEWER"))
            return 0, f"semble v0.9.1 [latest: {latest}]\n" if latest else "", ""

        def fetch(url):
            return {"urls": [{"upload_time_iso_8601": "2026-12-15T07:27:18Z"}]}

        self.assertEqual([item["latest"] for item in uv.census((), run, fetch)], ["0.9.3"])
        self.assertEqual(uv.outdated(run, "24h"), {"semble": "0.9.2"})


class Census(unittest.TestCase):
    def test_a_failing_channel_is_reported_not_raised(self):
        def broken():
            raise RuntimeError("brew outdated exited 1")

        result = census.census(
            ("homebrew", "uv"), NOW, 24, {"homebrew": broken, "uv": list}, refreshed=False
        )
        self.assertEqual(
            result["channels"]["homebrew"],
            {"candidates": [], "error": "brew outdated exited 1", "refreshed": False},
        )
        self.assertEqual(result["channels"]["uv"], {"candidates": [], "error": None})
        text = census.report(result)
        self.assertIn("homebrew: cannot be read: brew outdated exited 1", text)
        self.assertIn("uv: 0 newer, 0 past the age and not held", text)

    def test_report_marks_age_major_holds_and_stale_metadata(self):
        item = {
            **candidate("homebrew", "ffmpeg", "9.1", "10.0", ["kept at 9.1"]),
            "published": "2026-12-01T00:00:00+00:00",
        }
        result = census.census(
            ("homebrew",), NOW, 24, {"homebrew": lambda: [item]}, refreshed=False
        )
        lines = census.report(result).splitlines()
        self.assertEqual(
            lines[1], "homebrew (metadata not refreshed): 1 newer, 0 past the age and not held"
        )
        self.assertTrue(lines[2].startswith("  ffmpeg 9.1 -> 10.0, published "))
        self.assertTrue(lines[2].endswith("; past the age, major, kept at 9.1"))


if __name__ == "__main__":
    unittest.main()
