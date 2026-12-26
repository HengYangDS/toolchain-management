"""Plan builders for npm, mise and pnpm, with the host replaced."""

import json
import os
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from plan_fixtures import OLD, env_for

from toolchain_management import apply as applying
from toolchain_management import plan, plan_upgrade
from toolchain_management.channels import npm


class OtherChannels(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def npm_env(self, latest="2.0.0", other="1.0.0", outdated=None):
        oh = {"current": "1.0.0", "wanted": "1.1.0", "latest": latest}
        replies = {
            ("mise", "which", "npm"): (0, "/opt/mise/npm\n", ""),
            ("/opt/mise/npm", "outdated"): (1, json.dumps({"oh": oh, **(outdated or {})}), ""),
            ("/opt/mise/npm", "ls"): (
                0,
                json.dumps(
                    {"dependencies": {"oh": {"version": "1.0.0"}, "other": {"version": other}}}
                ),
                "",
            ),
            ("/opt/mise/npm", "prefix"): (0, "/opt/homebrew\n", ""),
        }

        def fetch(url):
            return {"time": {"2.0.0": OLD, "1.0.0": OLD}}

        return env_for(
            self.root,
            {
                "npm": [{"name": "oh", "allow_scripts": True}, {"name": "other"}, {"name": "gone"}],
                "mise": [{"name": "npm", "version": "12.2.3"}],
            },
            replies=replies,
            fetch=fetch,
        )

    def test_npm_upgrade(self):
        env = self.npm_env()
        built = plan.build(env, {"kind": "upgrade", "targets": ["npm:oh"], "packages": []})
        (action,) = built["actions"]
        self.assertEqual(
            (action["key"], action["from"], action["to"]), ("npm:oh", "1.0.0", "2.0.0")
        )
        self.assertEqual(
            action["commands"][0],
            ["/opt/mise/npm", "install", "-g", "oh@2.0.0", "--allow-scripts", "oh"],
        )
        self.assertEqual(action["verify"], {"installed": "2.0.0", "name": "oh"})
        self.assertEqual(
            action["in_use_paths"], ["/opt/homebrew/lib/node_modules/oh", "/opt/homebrew/bin/oh"]
        )
        self.assertEqual(env.catalog.entries("mise")[0]["name"], "npm")

    def test_another_npm_global_does_not_make_the_plan_stale(self):
        request = {"kind": "upgrade", "targets": ["npm:oh"], "packages": []}
        digests = [
            plan.build(self.npm_env(**moved), request)["digest"]
            for moved in ({}, {"other": "1.1.0"}, {"latest": "2.0.1"})
        ]
        self.assertEqual(digests[0], digests[1])
        self.assertNotEqual(digests[0], digests[2])

    def test_a_named_target_without_an_action_says_why(self):
        request = {"kind": "upgrade", "targets": ["npm:oh", "npm:other"], "packages": []}
        built = plan.build(self.npm_env(), request)
        self.assertEqual([action["key"] for action in built["actions"]], ["npm:oh"])
        reason = plan.NOTHING_LISTED
        self.assertEqual(built["held"], {"npm:other": reason})
        self.assertIn(f"  held npm:other: {reason}", plan.report(built))
        self.assertNotIn(plan.NOTHING_LISTED, plan.canonical(applying._parts(built)))

    def test_an_npm_global_missing_on_the_host_does_not_stop_an_unnamed_plan(self):
        env = self.npm_env(outdated={"gone": {"latest": "2.0.0"}})
        actions: list[dict] = []
        plan_upgrade._plan_npm(env, None, {}, actions)
        self.assertEqual([action["key"] for action in actions], ["npm:oh"])

    def test_npm_plan_asks_npm_for_every_release_and_lists_a_young_target(self):
        env = self.npm_env()
        inner, seen = env.run, []

        def run(cmd, timeout, env_vars=None):
            if list(cmd[1:]) == ["outdated", "-g", "--json"]:
                seen.append(dict(env_vars or {}))
                if (env_vars or {}).get("npm_config_min_release_age") != "0":
                    return 1, json.dumps({"oh": {"current": "1.0.0", "latest": "1.9.0"}}), ""
            return inner(cmd, timeout, env_vars)

        built = plan.build(
            replace(env, run=run), {"kind": "upgrade", "targets": ["npm:oh"], "packages": []}
        )
        self.assertEqual(seen, [npm.NO_AGE_ENV])
        (action,) = built["actions"]
        self.assertEqual(
            (action["key"], action["to"], action["published"]), ("npm:oh", "2.0.0", OLD)
        )

    def test_invalid_npm_outdated_json_is_a_command_error(self):
        def run(cmd, timeout, env=None):
            return 1, "npm warn something\n{", ""

        with self.assertRaisesRegex(RuntimeError, "npm outdated returned invalid JSON"):
            npm.outdated("/opt/mise/npm", run)

    def test_npm_refuses_undeclared_and_skips_current(self):
        env = self.npm_env(latest="1.0.0")
        with self.assertRaisesRegex(plan.PlanError, "not declared"):
            plan.build(env, {"kind": "upgrade", "targets": ["npm:ghost"], "packages": []})
        with self.assertRaisesRegex(plan.PlanError, "npm:gone is declared but not installed"):
            plan.build(env, {"kind": "upgrade", "targets": ["npm:gone"], "packages": []})
        self.assertEqual(
            plan.build(env, {"kind": "upgrade", "targets": ["npm:oh"], "packages": []})["actions"],
            [],
        )

    def mise_env(self, entry_version="latest", exclude=(), latest="0.31.0"):
        config = self.root / "mise.toml"
        config.write_text('[tools]\n"github:x/y" = "latest"\n', encoding="utf-8")
        rows = {
            "github:x/y": [
                {
                    "version": "0.30.0",
                    "requested_version": "latest",
                    "install_path": "/mise/0.30.0",
                    "installed": True,
                }
            ]
        }
        replies = {
            ("mise", "-C", "/", "ls"): (0, json.dumps(rows), ""),
            ("mise", "latest"): (0, f"0.30.0\n{latest}\n", ""),
            ("mise", "settings"): (0, json.dumps(list(exclude)), ""),
            ("mise", "-C", str(Path.home()), "config"): (
                0,
                json.dumps(
                    [
                        {"path": "/other", "tools": {}},
                        {"path": str(config), "tools": {"github:x/y": "latest"}},
                    ]
                ),
                "",
            ),
        }

        def gh(path):
            return [{"tag_name": "v0.31.0", "published_at": OLD}]

        return env_for(
            self.root,
            {"mise": [{"name": "github:x/y", "version": entry_version}]},
            replies=replies,
            gh=gh,
        ), config

    def test_mise_upgrade_and_catalog_followup(self):
        env, config = self.mise_env()
        built = plan.build(env, {"kind": "upgrade", "targets": ["mise:github:x/y"], "packages": []})
        (action,) = built["actions"]
        self.assertEqual(
            (action["from"], action["to"], action["requested"]), ("0.30.0", "0.31.0", "latest")
        )
        self.assertEqual(action["commands"], [["mise", "use", "--global", "github:x/y@latest"]])
        self.assertEqual(action["published"], OLD)
        self.assertIsNone(action["catalog_followup"])
        self.assertEqual(action["before"]["files"]["mise/config.toml"], config.read_text())
        pinned_env, _ = self.mise_env(entry_version="0.30.0")
        pinned = plan.build(
            pinned_env, {"kind": "upgrade", "targets": ["mise:github:x/y"], "packages": []}
        )["actions"][0]
        self.assertEqual(pinned["requested"], "0.31.0")
        self.assertEqual(
            pinned["catalog_followup"],
            {"file": "catalog/tools.toml", "key": "mise:github:x/y", "version": "0.31.0"},
        )
        excluded, _ = self.mise_env(exclude=["github:x/y"])
        self.assertTrue(
            plan.build(
                excluded, {"kind": "upgrade", "targets": ["mise:github:x/y"], "packages": []}
            )["actions"][0]["exempt"]
        )

    def test_an_older_latest_plans_nothing(self):
        request = {"kind": "upgrade", "targets": ["npm:oh"], "packages": []}
        self.assertEqual(plan.build(self.npm_env(latest="0.9.0"), request)["actions"], [])
        env, _ = self.mise_env(latest="0.29.0")
        request = {"kind": "upgrade", "targets": ["mise:github:x/y"], "packages": []}
        self.assertEqual(plan.build(env, request)["actions"], [])

    def test_mise_up_to_date_and_refusals(self):
        env, _ = self.mise_env()
        up = env_for(
            self.root,
            {
                "mise": [
                    {"name": "github:x/y", "version": "latest"},
                    {"name": "gone", "version": "latest"},
                ]
            },
            replies={
                ("mise", "-C", "/", "ls"): (
                    0,
                    json.dumps(
                        {
                            "github:x/y": [
                                {
                                    "version": "0.31.0",
                                    "requested_version": "latest",
                                    "installed": True,
                                }
                            ]
                        }
                    ),
                    "",
                ),
                ("mise", "latest"): (0, "0.31.0\n", ""),
                ("mise", "settings"): (0, "[]", ""),
                ("mise", "-C", str(Path.home()), "config"): (
                    0,
                    json.dumps([{"path": "/c", "tools": {"a": "1"}}]),
                    "",
                ),
            },
        )
        self.assertEqual(
            plan.build(up, {"kind": "upgrade", "targets": ["mise:github:x/y"], "packages": []})[
                "actions"
            ],
            [],
        )
        with self.assertRaisesRegex(plan.PlanError, "not declared"):
            plan.build(env, {"kind": "upgrade", "targets": ["mise:nope"], "packages": []})
        with self.assertRaisesRegex(plan.PlanError, "not installed"):
            plan.build(up, {"kind": "upgrade", "targets": ["mise:gone"], "packages": []})

    def test_mise_rollback_restores_config_and_request(self):
        state = self.root / "state"
        folder = state / "receipts" / "r3"
        (folder / "before" / "mise").mkdir(parents=True)
        saved = '[tools]\n"github:x/y" = "0.30.0"\n'
        (folder / "before" / "mise" / "config.toml").write_text(saved, encoding="utf-8")
        (folder / "receipt.json").write_text(
            json.dumps(
                {
                    "id": "r3",
                    "actions": [
                        {
                            "channel": "mise",
                            "name": "github:x/y",
                            "from": "0.30.0",
                            "to": "0.31.0",
                            "state": {"installed": "0.30.0", "requested": "0.30.0"},
                            "status": "ok",
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        env, _ = self.mise_env()
        action = plan.build(env, {"kind": "rollback", "receipt": "r3"})["actions"][0]
        self.assertEqual(action["commands"], [["mise", "use", "--global", "github:x/y@0.30.0"]])
        self.assertEqual(action["verify"]["config_sha256"], plan.sha(saved))
        self.assertEqual(action["verify"]["requested"], "0.30.0")
        self.assertEqual(action["to"], "0.30.0")

    def test_mise_rollback_of_a_latest_entry_asks_for_the_saved_version(self):
        state = self.root / "state"
        folder = state / "receipts" / "r4"
        (folder / "before" / "mise").mkdir(parents=True)
        (folder / "before" / "mise" / "config.toml").write_text(
            '[tools]\n"github:x/y" = "latest"\n', encoding="utf-8"
        )
        (folder / "receipt.json").write_text(
            json.dumps(
                {
                    "id": "r4",
                    "actions": [
                        {
                            "channel": "mise",
                            "name": "github:x/y",
                            "from": "0.30.0",
                            "to": "0.31.0",
                            "state": {"installed": "0.30.0", "requested": "latest"},
                            "status": "ok",
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        env, _ = self.mise_env()
        action = plan.build(env, {"kind": "rollback", "receipt": "r4"})["actions"][0]
        self.assertEqual(action["commands"], [["mise", "use", "--global", "github:x/y@0.30.0"]])
        self.assertEqual(action["verify"]["requested"], "0.30.0")
        self.assertNotIn("config_sha256", action["verify"])
        self.assertTrue(any("latest" in note for note in action["notes"]))


class PnpmChannel(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def pnpm_env(self, installed="1.0.0", latest="2.0.0", enabled=True, service=True, backup=True):
        dependencies = (
            {
                "paperclipai": {
                    "version": installed,
                    "path": "/g/1374/node_modules/paperclipai",
                }
            }
            if installed
            else {}
        )
        replies = {
            ("pnpm", "ls"): (
                0,
                json.dumps([{"path": "/g/v11", "dependencies": dependencies}]),
                "",
            ),
            ("pnpm", "bin", "-g"): (0, "/Users/x/Library/pnpm\n", ""),
            ("launchctl", "print-disabled"): (
                0,
                f'\t\t"ing.paperclip.paperclipai" => {"enabled" if enabled else "disabled"}\n',
                "",
            ),
        }
        document = {
            "dist-tags": {"latest": latest, "nightly": "9.0.0-nightly.1"},
            "time": {latest: OLD, "9.0.0-nightly.1": "2026-12-20T00:00:00Z", "1.0.0": OLD},
        }
        entry: dict = {"name": "paperclipai"}
        if service:
            entry["service"] = {
                "label": "ing.paperclip.paperclipai",
                "health": "http://127.0.0.1:3100/api/health",
                "version_field": "version",
            }
            if backup:
                entry["service"]["backup"] = {
                    "command": [
                        "~/Library/pnpm/paperclipai",
                        "db:backup",
                        "-c",
                        "~/cfg.json",
                        "--json",
                    ],
                    "file_field": "backupFile",
                }
        return env_for(self.root, {"pnpm": [entry]}, replies=replies, fetch=lambda url: document)

    def backup_command(self):
        return [
            os.path.expanduser("~/Library/pnpm/paperclipai"),
            "db:backup",
            "-c",
            os.path.expanduser("~/cfg.json"),
            "--json",
        ]

    def test_pnpm_upgrade_backs_up_installs_and_restarts(self):
        env = self.pnpm_env()
        request = {"kind": "upgrade", "targets": ["pnpm:paperclipai"], "packages": []}
        (action,) = plan.build(env, request)["actions"]
        work = str(plan.work_dir(env, request))
        self.assertEqual(
            (action["key"], action["from"], action["to"]), ("pnpm:paperclipai", "1.0.0", "2.0.0")
        )
        self.assertEqual(action["published"], OLD)
        self.assertEqual(
            action["commands"],
            [
                self.backup_command(),
                ["pnpm", "--dir", work, "add", "-g", "paperclipai@2.0.0"],
                ["launchctl", "kickstart", "-k", f"gui/{os.getuid()}/ing.paperclip.paperclipai"],
            ],
        )
        self.assertEqual(
            action["verify"],
            {
                "installed": "2.0.0",
                "name": "paperclipai",
                "health": "http://127.0.0.1:3100/api/health",
                "version_field": "version",
            },
        )
        self.assertEqual(
            action["in_use_paths"],
            ["/g/1374/node_modules/paperclipai", "/Users/x/Library/pnpm/paperclipai"],
        )
        self.assertEqual(action["before"]["state"], {"installed": "1.0.0", "service_enabled": True})
        self.assertTrue(Path(work).is_dir())
        whole = plan.build(env, {"kind": "upgrade", "targets": [], "packages": []})["actions"]
        self.assertEqual([a["key"] for a in whole], ["pnpm:paperclipai"])

    def test_pnpm_upgrade_with_a_disabled_launchagent_and_no_service(self):
        disabled = self.pnpm_env(enabled=False)
        action = plan.build(
            disabled, {"kind": "upgrade", "targets": ["pnpm:paperclipai"], "packages": []}
        )["actions"][0]
        self.assertEqual(len(action["commands"]), 2)
        self.assertEqual(action["commands"][0], self.backup_command())
        self.assertEqual(action["commands"][1][0], "pnpm")
        self.assertNotIn("health", action["verify"])
        self.assertFalse(action["before"]["state"]["service_enabled"])
        self.assertTrue(any("disabled" in note for note in action["notes"]))
        plain = self.pnpm_env(service=False)
        bare = plan.build(
            plain, {"kind": "upgrade", "targets": ["pnpm:paperclipai"], "packages": []}
        )["actions"][0]
        self.assertEqual(len(bare["commands"]), 1)
        self.assertEqual(bare["commands"][0][0], "pnpm")
        self.assertEqual(bare["verify"], {"installed": "2.0.0", "name": "paperclipai"})

    def test_an_older_latest_plans_nothing(self):
        request = {"kind": "upgrade", "targets": ["pnpm:paperclipai"], "packages": []}
        self.assertEqual(plan.build(self.pnpm_env(latest="0.9.0"), request)["actions"], [])

    def test_pnpm_up_to_date_and_refusals(self):
        up = self.pnpm_env(installed="2.0.0", latest="2.0.0")
        self.assertEqual(
            plan.build(up, {"kind": "upgrade", "targets": ["pnpm:paperclipai"], "packages": []})[
                "actions"
            ],
            [],
        )
        with self.assertRaisesRegex(plan.PlanError, "not declared"):
            plan.build(up, {"kind": "upgrade", "targets": ["pnpm:ghost"], "packages": []})
        missing = self.pnpm_env(installed="")
        with self.assertRaisesRegex(plan.PlanError, "not installed"):
            plan.build(
                missing, {"kind": "upgrade", "targets": ["pnpm:paperclipai"], "packages": []}
            )
        broken = env_for(
            self.root,
            {"pnpm": [{"name": "paperclipai"}]},
            replies={
                ("pnpm", "ls"): (
                    0,
                    json.dumps([{"dependencies": {"paperclipai": {"version": "1"}}}]),
                    "",
                ),
                ("pnpm", "bin", "-g"): (0, "/bin\n", ""),
            },
            fetch=lambda url: {"dist-tags": {}},
        )
        with self.assertRaisesRegex(plan.PlanError, "registry could not be read"):
            plan.build(broken, {"kind": "upgrade", "targets": ["pnpm:paperclipai"], "packages": []})

    def rollback_env(self, stdout=None, enabled=True):
        state = self.root / "state"
        folder = state / "receipts" / "r5"
        folder.mkdir(parents=True, exist_ok=True)
        backup = self.backup_command()
        runs = [{"command": backup, "stdout": stdout, "exit": 0}] if stdout is not None else []
        (folder / "receipt.json").write_text(
            json.dumps(
                {
                    "id": "r5",
                    "actions": [
                        {
                            "channel": "pnpm",
                            "name": "paperclipai",
                            "from": "1.0.0",
                            "to": "2.0.0",
                            "state": {"installed": "1.0.0", "service_enabled": True},
                            "commands": [
                                backup,
                                ["pnpm", "--dir", "/w", "add", "-g", "paperclipai@2.0.0"],
                            ],
                            "runs": runs,
                            "status": "ok",
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        return self.pnpm_env(installed="2.0.0", latest="2.0.0", enabled=enabled)

    def test_pnpm_rollback_reinstalls_restarts_and_names_the_backup(self):
        stdout = (
            'banner\n{\n  "backupFile": "/b/paperclip-pre-upgrade-1.sql.gz"\n}\nBackup completed.\n'
        )
        env = self.rollback_env(stdout)
        request = {"kind": "rollback", "receipt": "r5"}
        (action,) = plan.build(env, request)["actions"]
        work = str(plan.work_dir(env, request))
        self.assertEqual(
            action["commands"],
            [
                ["pnpm", "--dir", work, "add", "-g", "paperclipai@1.0.0"],
                ["launchctl", "kickstart", "-k", f"gui/{os.getuid()}/ing.paperclip.paperclipai"],
            ],
        )
        self.assertEqual((action["from"], action["to"]), ("2.0.0", "1.0.0"))
        self.assertEqual(action["verify"]["installed"], "1.0.0")
        self.assertEqual(action["verify"]["health"], "http://127.0.0.1:3100/api/health")
        self.assertTrue(any("/b/paperclip-pre-upgrade-1.sql.gz" in n for n in action["notes"]))
        self.assertTrue(any("by hand" in n for n in action["notes"]))
        self.assertEqual(
            action["in_use_paths"],
            ["/g/1374/node_modules/paperclipai", "/Users/x/Library/pnpm/paperclipai"],
        )

    def test_pnpm_rollback_without_a_recorded_backup_or_enabled_service(self):
        env = self.rollback_env("no json here\n")
        action = plan.build(env, {"kind": "rollback", "receipt": "r5"})["actions"][0]
        self.assertTrue(any("records no backup file" in n for n in action["notes"]))
        self.assertEqual(len(action["commands"]), 2)
        disabled = self.rollback_env(None, enabled=False)
        bare = plan.build(disabled, {"kind": "rollback", "receipt": "r5"})["actions"][0]
        self.assertEqual(len(bare["commands"]), 1)
        self.assertNotIn("health", bare["verify"])
        self.assertTrue(any("disabled" in n for n in bare["notes"]))


if __name__ == "__main__":
    unittest.main()
