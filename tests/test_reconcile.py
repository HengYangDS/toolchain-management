"""Reconcile across channels, its report and the status summary built on it."""

import tempfile
import unittest
from pathlib import Path

from support import load, runner

from toolchain_management import reconcile, status
from toolchain_management.channels import compare


def agrees(n: int) -> dict:
    names = [str(i) for i in range(n)]
    return compare(names, names)


class Reconcile(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.catalog = load(
            Path(self.folder.name), {"taps": [{"name": "a/b"}], "pnpm": [{"name": "x"}]}
        )

    def tearDown(self):
        self.folder.cleanup()

    def test_a_failing_channel_is_reported_not_raised(self):
        def broken():
            raise RuntimeError("brew tap exited 1")

        read = {"tap": broken, "pnpm": lambda: compare(["x"], ["x"])}
        result = reconcile.reconcile(self.catalog, ("tap", "pnpm"), read=read)
        self.assertEqual(result["channels"]["tap"]["error"], "brew tap exited 1")
        self.assertEqual(result["channels"]["tap"]["declared"], 1)
        self.assertIsNone(result["channels"]["pnpm"]["error"])
        self.assertEqual(reconcile.differing(result), ["tap"])
        self.assertIn("Homebrew taps: cannot be read: brew tap exited 1", reconcile.report(result))
        self.assertTrue(reconcile.report(result).endswith("Result: 1 of 2 channels differ (tap)."))

    def test_the_readers_are_bound_to_the_catalog(self):
        run = runner(
            {
                ("brew", "tap"): (0, "a/b\n", ""),
                ("pnpm", "ls"): (0, '[{"dependencies": {"x": {}}}]', ""),
            }
        )
        result = reconcile.reconcile(self.catalog, ("tap", "pnpm"), run=run)
        self.assertEqual(reconcile.differing(result), [])
        self.assertTrue(reconcile.report(result).endswith("Result: all 2 channels agree."))

    def test_report_lists_three_kinds_of_difference(self):
        result = {
            "generated_at": "2026-12-17T08:30:00+00:00",
            "catalog": "/c",
            "channels": {
                "cask": compare(["gone", "a"], ["a", "open-design", "open-worker"]),
                "formula": {**agrees(3), "installed": 6, "requested": 5},
                "uv": compare(
                    ["glmocr"],
                    ["glmocr"],
                    [
                        {
                            "name": "glmocr",
                            "declared": "requirement glmocr[serve]",
                            "installed": "requirement glmocr[layout]",
                        }
                    ],
                ),
                "tap": agrees(11),
            },
        }
        text = reconcile.report(result)
        for line in (
            "Homebrew casks: declared 2, installed 3",
            "  - declared, not installed: gone",
            "  - installed, not declared: open-design, open-worker",
            "  - glmocr differs: declared requirement glmocr[serve];"
            " installed requirement glmocr[layout]",
            "Homebrew formulae: agrees (declared 3, installed 6 (5 on request))",
            "Homebrew taps: agrees (declared 11, installed 11)",
            "Result: 2 of 4 channels differ (cask, uv).",
        ):
            self.assertIn(line, text.splitlines())


class Status(unittest.TestCase):
    def test_status_counts_entries_and_names_the_owners(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog = load(Path(folder), {"taps": [{"name": "a/b"}]})
            reconciled = {
                "generated_at": "x",
                "catalog": folder,
                "channels": {"tap": compare(["a/b"], [])},
            }
            result = status.status(
                catalog, reconciled, {"apps": [], "executables": [], "errors": []}
            )
        self.assertEqual(result["entries"]["tap"], 1)
        self.assertEqual(result["entries"]["uv"], 0)
        self.assertEqual(result["differing"], ["tap"])
        self.assertEqual(
            result["unmanaged"],
            [
                {
                    "source": "Agent Skills",
                    "owner": "the SKILLS session",
                    "note": "",
                    "apps": (),
                    "paths": (),
                }
            ],
        )
        self.assertFalse(status.unclaimed(result))
        lines = status.report(result).splitlines()
        self.assertEqual(
            lines[1], "Reconcile: Homebrew taps differ; run `toolchain reconcile` for the entries"
        )
        self.assertEqual(
            lines[-3:],
            [
                "Owned elsewhere:",
                "  - Agent Skills: the SKILLS session",
                "Ownership discovery: nothing unclaimed",
            ],
        )


if __name__ == "__main__":
    unittest.main()
