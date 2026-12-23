"""Plan builders for App Store apps, with the host replaced."""

import json
import tempfile
import unittest
from pathlib import Path

from plan_fixtures import env_for

from toolchain_management import plan

TASKA = {
    "adamID": 6741809383,
    "name": "Taska",
    "version": "2.5",
    "path": "/System/Volumes/Data/Applications/Taska.app",
}
WPS = {
    "adamID": 1443749478,
    "name": "WPS Office",
    "version": "12.1.30313",
    "path": "/System/Volumes/Data/Applications/wpsoffice.app",
}


def ndjson(*records):
    return "".join(json.dumps(r) + "\n" for r in records)


class MasChannel(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def mas_env(
        self,
        installed=(TASKA, WPS),
        outdated=(...),
        spotlight="/:\n\tIndexing enabled.\n",
        tools=None,
    ):
        pending = self.pending() if outdated == (...) else outdated
        replies = {
            ("mdutil", "-s"): (0, spotlight, ""),
            ("mas", "list", "--json"): (0, ndjson(*installed), ""),
            ("mas", "outdated", "--json"): (0, ndjson(*pending), ""),
        }
        return env_for(
            self.root,
            {
                "mas": tools
                if tools is not None
                else [{"name": "Taska", "id": 6741809383}, {"name": "WPS Office", "id": 1443749478}]
            },
            replies=replies,
        )

    def pending(self):
        return [{**TASKA, "newVersion": "2.5.1"}]

    def test_mas_upgrade_action(self):
        env = self.mas_env()
        built = plan.build(env, {"kind": "upgrade", "targets": ["mas:Taska"], "packages": []})
        (action,) = built["actions"]
        self.assertEqual(
            (action["key"], action["from"], action["to"]), ("mas:Taska", "2.5", "2.5.1")
        )
        self.assertEqual(action["commands"], [["mas", "upgrade", "6741809383"]])
        self.assertEqual(action["app_bundles"], ["/Applications/Taska.app"])
        self.assertTrue(action["exempt"])
        self.assertIsNone(action["published"])
        self.assertEqual(
            action["verify"], {"installed": "2.5.1", "name": "Taska", "path": TASKA["path"]}
        )
        self.assertTrue(any("no rollback is offered" in n for n in action["notes"]))
        self.assertTrue(any("release age does not apply" in n for n in action["notes"]))

    def test_another_app_does_not_make_the_plan_stale(self):
        request = {"kind": "upgrade", "targets": ["mas:Taska"], "packages": []}
        moved = {**WPS, "version": "99"}
        other = self.mas_env(
            installed=(TASKA, moved), outdated=(*self.pending(), {**moved, "newVersion": "100"})
        )
        self.assertEqual(
            plan.build(self.mas_env(), request)["digest"], plan.build(other, request)["digest"]
        )

    def test_mas_up_to_date_and_refusals(self):
        env = self.mas_env()
        built = plan.build(env, {"kind": "upgrade", "targets": [], "packages": []})
        self.assertEqual([a["key"] for a in built["actions"]], ["mas:Taska"])
        with self.assertRaises(plan.PlanError) as ctx:
            plan.build(env, {"kind": "upgrade", "targets": ["mas:Nope"], "packages": []})
        self.assertIn("not declared", str(ctx.exception))
        missing = self.mas_env(installed=(WPS,))
        with self.assertRaises(plan.PlanError) as ctx:
            plan.build(missing, {"kind": "upgrade", "targets": ["mas:Taska"], "packages": []})
        self.assertIn("not installed", str(ctx.exception))
        pathless = self.mas_env(installed=({**TASKA, "path": ""}, WPS))
        with self.assertRaises(plan.PlanError) as ctx:
            plan.build(pathless, {"kind": "upgrade", "targets": ["mas:Taska"], "packages": []})
        self.assertIn("names no app path", str(ctx.exception))
        off = self.mas_env(spotlight="/:\n\tIndexing disabled.\n")
        with self.assertRaises(plan.PlanError) as ctx:
            plan.build(off, {"kind": "upgrade", "targets": ["mas:Taska"], "packages": []})
        self.assertIn("Spotlight", str(ctx.exception))
        odd = self.mas_env(spotlight="")
        with self.assertRaises(plan.PlanError) as ctx:
            plan.build(odd, {"kind": "upgrade", "targets": ["mas:Taska"], "packages": []})
        self.assertIn("indexing state", str(ctx.exception))

    def test_mas_rollback_is_refused(self):
        env = self.mas_env()
        folder = env.state_dir / "receipts" / "r7"
        folder.mkdir(parents=True)
        (folder / "receipt.json").write_text(
            json.dumps(
                {
                    "id": "r7",
                    "actions": [
                        {
                            "channel": "mas",
                            "name": "Taska",
                            "from": "2.5",
                            "to": "2.5.1",
                            "status": "ok",
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        with self.assertRaises(plan.PlanError) as ctx:
            plan.build(env, {"kind": "rollback", "receipt": "r7"})
        self.assertIn("no rollback offered", str(ctx.exception))
        self.assertIn("App Store", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
