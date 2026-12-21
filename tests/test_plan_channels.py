"""Plan builders for npm and mise, with the host replaced."""

import json
import tempfile
import unittest
from pathlib import Path

from plan_fixtures import OLD, env_for

from toolchain_management import plan


class OtherChannels(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def npm_env(self, latest="2.0.0"):
        replies = {
            ("mise", "which", "npm"): (0, "/opt/mise/npm\n", ""),
            ("/opt/mise/npm", "outdated"): (
                1,
                json.dumps({"oh": {"current": "1.0.0", "wanted": "1.1.0", "latest": latest}}),
                "",
            ),
            ("/opt/mise/npm", "ls"): (
                0,
                json.dumps(
                    {"dependencies": {"oh": {"version": "1.0.0"}, "npm": {"version": "11"}}}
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
                "npm": [{"name": "oh", "allow_scripts": True}, {"name": "other"}],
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

    def test_npm_refuses_undeclared_and_skips_current(self):
        env = self.npm_env(latest="1.0.0")
        with self.assertRaisesRegex(plan.PlanError, "not declared"):
            plan.build(env, {"kind": "upgrade", "targets": ["npm:ghost"], "packages": []})
        self.assertEqual(
            plan.build(env, {"kind": "upgrade", "targets": ["npm:oh"], "packages": []})["actions"],
            [],
        )

    def mise_env(self, entry_version="latest", exclude=()):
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
            ("mise", "ls"): (0, json.dumps(rows), ""),
            ("mise", "latest"): (0, "0.30.0\n0.31.0\n", ""),
            ("mise", "settings"): (0, json.dumps(list(exclude)), ""),
            ("mise", "-C"): (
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
                ("mise", "ls"): (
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
                ("mise", "-C"): (0, json.dumps([{"path": "/c", "tools": {"a": "1"}}]), ""),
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
