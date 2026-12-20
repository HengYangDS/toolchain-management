"""Ownership discovery: app and PATH claims, owner candidates, unread sources and the report."""

import json
import os
import stat
import tempfile
import unittest
from pathlib import Path

from support import load

from toolchain_management import ownership, status

POLICY = {
    "age": {"source": "mise:minimum_release_age"},
    "execution": {"actors": ["host-supply-chain"]},
    "unmanaged": [
        {
            "source": "Apps installed outside Homebrew",
            "owner": "the owner",
            "apps": ["/Applications/Policy.app"],
            "paths": ["~/toolbox"],
        }
    ],
}


def executable(path: Path, target: str | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if target:
        path.symlink_to(target)
    else:
        path.write_text("#!/bin/sh\n", encoding="utf-8")
        path.chmod(path.stat().st_mode | stat.S_IXUSR)


class Discovery(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(os.path.realpath(self.folder.name))
        self.apps = self.root / "Applications"
        for name in ("Claimed", "Helper", "Orphan", "Policy", "Store"):
            (self.apps / f"{name}.app" / "Contents" / "MacOS").mkdir(parents=True)
        (self.apps / "Store.app" / "Contents" / "_MASReceipt").write_text("x", encoding="utf-8")
        (self.apps / "quarto" / "bin").mkdir(parents=True)
        self.bin = self.root / "bin"
        self.prefix_bin = self.root / "prefix" / "bin"
        executable(self.apps / "Claimed.app" / "Contents" / "MacOS" / "tool")
        executable(self.apps / "Policy.app" / "Contents" / "MacOS" / "ptool")
        executable(self.apps / "quarto" / "bin" / "quarto")
        executable(self.apps / "Orphan.app" / "Contents" / "MacOS" / "orphan")
        executable(
            self.bin / "tool", str(self.apps / "Claimed.app" / "Contents" / "MacOS" / "tool")
        )
        executable(
            self.bin / "ptool", str(self.apps / "Policy.app" / "Contents" / "MacOS" / "ptool")
        )
        executable(self.bin / "mystery")
        executable(
            self.bin / "orphan", str(self.apps / "Orphan.app" / "Contents" / "MacOS" / "orphan")
        )
        executable(self.bin / "quarto", str(self.apps / "quarto" / "bin" / "quarto"))
        executable(
            self.bin / "storetool",
            str(self.apps / "Store.app" / "Contents" / "MacOS" / "storetool"),
        )
        executable(self.apps / "Store.app" / "Contents" / "MacOS" / "storetool")
        executable(self.prefix_bin / "brew-tool")
        (self.bin / "notes.txt").write_text("not executable", encoding="utf-8")
        self.replies = {
            ("brew", "info", "--json=v2", "--cask"): (
                0,
                json.dumps(
                    {
                        "casks": [
                            {
                                "token": "claimed",
                                "artifacts": [
                                    {"app": ["Claimed.app"], "target": "/Applications/Claimed.app"}
                                ],
                            },
                            {"token": "pkgcask", "artifacts": [{"pkg": ["helper.pkg"]}]},
                            {"token": "quartocask", "artifacts": [{"pkg": ["quarto.pkg"]}]},
                        ]
                    }
                ),
                "",
            ),
            ("brew", "--prefix"): (0, str(self.root / "prefix") + "\n", ""),
            ("mise", "doctor", "--json"): (
                0,
                json.dumps(
                    {
                        "dirs": {
                            "data": str(self.root / "mise"),
                            "shims": str(self.root / "mise/shims"),
                        }
                    }
                ),
                "",
            ),
            ("uv", "tool", "dir", "--bin"): (0, str(self.root / "uvbin") + "\n", ""),
            ("pnpm", "bin", "-g"): (0, str(self.root / "pnpm") + "\n", ""),
            ("go", "env", "GOBIN", "GOPATH"): (0, f"\n{self.root / 'go'}\n", ""),
            ("npm", "prefix", "-g"): (0, str(self.root / "prefix") + "\n", ""),
        }
        self.catalog = load(
            self.root / "catalog",
            {
                "casks": [
                    {"name": "claimed"},
                    {"name": "pkgcask", "apps": ["/Applications/Helper.app"]},
                    {"name": "quartocask", "paths": ["/Applications/quarto"]},
                ]
            },
            POLICY,
        )

    def discover(self, replies=None, path=None):
        table = dict(self.replies)
        table.update(replies or {})

        def run(cmd, timeout, env=None):
            for prefix, reply in table.items():
                if tuple(cmd[: len(prefix)]) == prefix:
                    return reply
            raise AssertionError(f"unexpected {cmd}")

        roots = path if path is not None else os.pathsep.join([str(self.bin), str(self.prefix_bin)])
        return ownership.discover(self.catalog, run, applications=str(self.apps), path=roots)

    def test_claims_and_owner_candidates(self):
        found = self.discover()
        self.assertEqual(found["apps"], [{"path": str(self.apps / "Orphan.app")}])
        self.assertEqual(found["errors"], [])
        self.assertEqual(
            found["executables"],
            [
                {
                    "path": str(self.bin / "mystery"),
                    "resolved": str(self.bin / "mystery"),
                    "owner": None,
                },
                {
                    "path": str(self.bin / "orphan"),
                    "resolved": str(self.apps / "Orphan.app" / "Contents" / "MacOS" / "orphan"),
                    "owner": str(self.apps / "Orphan.app"),
                },
            ],
        )

    def test_unread_cask_source_reports_no_apps(self):
        found = self.discover({("brew", "info", "--json=v2", "--cask"): (1, "", "brew broke")})
        self.assertEqual(found["apps"], [])
        self.assertEqual(found["executables"], [])
        self.assertTrue(any("brew broke" in e for e in found["errors"]))

    def test_malformed_cask_json_is_an_unread_source(self):
        found = self.discover({("brew", "info", "--json=v2", "--cask"): (0, "not json", "")})
        self.assertEqual(found["apps"], [])
        self.assertEqual(found["executables"], [])
        self.assertTrue(any("invalid JSON" in e for e in found["errors"]))

    def test_executable_into_an_app_store_app_is_claimed(self):
        executable(self.apps / "Store.app" / "Contents" / "MacOS" / "storetool")
        found = self.discover(path=str(self.bin))
        self.assertEqual(
            [e["path"] for e in found["executables"]],
            [str(self.bin / "mystery"), str(self.bin / "orphan")],
        )

    def test_mise_doctor_exit_one_still_reads_its_dirs(self):
        found = self.discover(
            {("mise", "doctor", "--json"): (1, self.replies[("mise", "doctor", "--json")][1], "")}
        )
        self.assertEqual(found["errors"], [])
        found = self.discover({("mise", "doctor", "--json"): (1, "not json", "broke")})
        self.assertTrue(any("mise doctor --json" in e for e in found["errors"]))

    def test_unread_prefix_reports_no_executables(self):
        found = self.discover({("go", "env", "GOBIN", "GOPATH"): (1, "", "no go")})
        self.assertEqual(found["executables"], [])
        self.assertEqual(found["apps"], [{"path": str(self.apps / "Orphan.app")}])
        self.assertTrue(any("no go" in e for e in found["errors"]))

    def test_report_names_unclaimed_software(self):
        catalog = load(self.root / "catalog", {"casks": [{"name": "claimed"}]}, POLICY)
        result = status.status(
            catalog,
            {"generated_at": "x", "catalog": "c", "channels": {}},
            {
                "apps": [{"path": "/Applications/Orphan.app"}],
                "executables": [{"path": "/usr/local/bin/x", "resolved": "/opt/x", "owner": None}],
                "errors": [],
            },
        )
        self.assertTrue(status.unclaimed(result))
        text = status.report(result)
        self.assertIn("Unclaimed apps (1):", text)
        self.assertIn("  - /Applications/Orphan.app", text)
        self.assertIn("  - /usr/local/bin/x -> /opt/x", text)


if __name__ == "__main__":
    unittest.main()
