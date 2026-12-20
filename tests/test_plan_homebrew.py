"""Plan builders for Homebrew formulae and casks, and the Homebrew helpers, with a fake host."""

import json
import tempfile
import unittest
from pathlib import Path

from plan_fixtures import OLD, env_for, fake_run

from toolchain_management import plan
from toolchain_management.channels import homebrew
from toolchain_management.plan_homebrew import ROLLBACK_NOTE

JQ_INFO = {
    "name": "jq",
    "full_name": "jq",
    "tap": "homebrew/core",
    "ruby_source_path": "Formula/j/jq.rb",
}
ORCA_INFO = {
    "token": "orca",
    "full_token": "orca",
    "tap": "homebrew/cask",
    "ruby_source_path": "Casks/o/orca.rb",
    "artifacts": [
        {"app": ["Orca.app"], "target": "/Applications/Orca.app"},
        {"binary": [{"target": "/usr/local/bin/orca"}]},
    ],
}
OUTDATED = {
    "formulae": [
        {"name": "jq", "installed_versions": ["1.7"], "current_version": "1.8", "pinned": False},
        {
            "name": "pinny",
            "installed_versions": ["1.0"],
            "current_version": "2.0",
            "pinned": True,
            "pinned_version": "1.0",
        },
        {"name": "can1357/tap/omp", "installed_versions": ["1.0"], "current_version": "1.1"},
    ],
    "casks": [
        {"name": "orca", "installed_versions": ["1.4.0"], "current_version": "1.4.1"},
        {"name": "win", "installed_versions": ["1.0"], "current_version": "1.1"},
    ],
}


def replies(info_cask=None):
    return {
        ("brew", "outdated", "--json=v2"): (0, json.dumps(OUTDATED), ""),
        ("brew", "--cellar"): (0, "/opt/homebrew/Cellar\n", ""),
        ("brew", "info", "--json=v2", "--formula", "jq"): (
            0,
            json.dumps({"formulae": [JQ_INFO]}),
            "",
        ),
        ("brew", "info", "--json=v2", "--formula", "can1357/tap/omp"): (
            0,
            json.dumps(
                {
                    "formulae": [
                        {
                            "name": "omp",
                            "full_name": "can1357/tap/omp",
                            "tap": "can1357/tap",
                            "ruby_source_path": "Formula/omp.rb",
                        }
                    ]
                }
            ),
            "",
        ),
        ("brew", "info", "--json=v2", "--cask", "orca"): (
            0,
            json.dumps({"casks": [ORCA_INFO]}),
            "",
        ),
        ("brew", "info", "--json=v2", "--cask", "win"): (
            0,
            json.dumps(
                {"casks": [{"token": "win", "artifacts": [{"pkg": ["win.pkg"]}]}]}
                if info_cask is None
                else info_cask
            ),
            "",
        ),
    }


def gh(path):
    if "commits?" in path:
        return [{"sha": "abc", "commit": {"committer": {"date": OLD}}}]
    return []


class HomebrewPlan(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.tools = {
            "formulae": [{"name": "jq"}, {"name": "pinny"}, {"name": "can1357/tap/omp"}],
            "casks": [{"name": "orca"}, {"name": "win", "apps": ["/Applications/Windows App.app"]}],
        }

    def env(self, tools=None, extra=None, gh_fn=gh):
        table = replies()
        table.update(extra or {})
        return env_for(self.root, tools or self.tools, replies=table, gh=gh_fn)

    def test_formula_upgrade_action(self):
        env = self.env()
        built = plan.build(env, {"kind": "upgrade", "targets": ["formula:jq"], "packages": []})
        (action,) = built["actions"]
        keg = "/opt/homebrew/Cellar/jq/1.7"
        self.assertEqual(
            (action["channel"], action["key"], action["from"], action["to"]),
            ("formula", "formula:jq", "1.7", "1.8"),
        )
        self.assertEqual(action["command"], ["brew", "upgrade", "--formula", "jq"])
        self.assertEqual(action["published"], OLD)
        self.assertEqual(action["in_use_paths"], [keg])
        self.assertEqual(action["in_use_lsof"], [keg])
        self.assertEqual(action["verify"], {"installed": "1.8", "name": "jq", "kind": "formula"})
        self.assertEqual(action["before"]["state"], {"installed": "1.7", "keg": keg})
        self.assertEqual(action["rollback"], {"offered": False, "note": ROLLBACK_NOTE})
        self.assertIn(ROLLBACK_NOTE, action["notes"])
        self.assertIn("note: no rollback offered", plan.report(built))

    def test_cask_upgrade_action_names_its_bundles(self):
        env = self.env()
        built = plan.build(env, {"kind": "upgrade", "targets": ["cask:orca"], "packages": []})
        (action,) = built["actions"]
        self.assertEqual(action["command"], ["brew", "upgrade", "--cask", "orca"])
        self.assertEqual(action["app_bundles"], ["/Applications/Orca.app"])
        self.assertEqual(action["in_use_paths"], [])
        self.assertEqual(action["verify"]["bundles"], ["/Applications/Orca.app"])
        self.assertEqual(
            action["before"]["state"], {"installed": "1.4.0", "bundles": ["/Applications/Orca.app"]}
        )
        declared = plan.build(env, {"kind": "upgrade", "targets": ["cask:win"], "packages": []})
        self.assertEqual(declared["actions"][0]["app_bundles"], ["/Applications/Windows App.app"])

    def test_pinned_explicit_target_outside_outdated_is_refused(self):
        outdated = {
            "formulae": [r for r in OUTDATED["formulae"] if r["name"] != "pinny"],
            "casks": [],
        }
        pinned = {
            "name": "pinny",
            "installed_versions": ["1.0"],
            "current_version": "1.0",
            "pinned": True,
            "pinned_version": "1.0",
        }
        env = self.env(
            extra={
                ("brew", "outdated", "--json=v2"): (0, json.dumps(outdated), ""),
                ("brew", "info", "--json=v2", "--formula", "pinny"): (
                    0,
                    json.dumps({"formulae": [pinned]}),
                    "",
                ),
            }
        )
        with self.assertRaisesRegex(plan.PlanError, "pinned in Homebrew at 1.0"):
            plan.build(env, {"kind": "upgrade", "targets": ["formula:pinny"], "packages": []})

    def test_formula_probes_every_installed_keg(self):
        outdated = {"formulae": [OUTDATED["formulae"][0]], "casks": []}
        outdated["formulae"][0] = {**outdated["formulae"][0], "installed_versions": ["1.6", "1.7"]}
        env = self.env(extra={("brew", "outdated", "--json=v2"): (0, json.dumps(outdated), "")})
        (action,) = plan.build(env, {"kind": "upgrade", "targets": ["formula:jq"], "packages": []})[
            "actions"
        ]
        kegs = ["/opt/homebrew/Cellar/jq/1.6", "/opt/homebrew/Cellar/jq/1.7"]
        self.assertEqual(action["in_use_paths"], kegs)
        self.assertEqual(action["in_use_lsof"], kegs)
        self.assertEqual(action["before"]["state"]["keg"], kegs[-1])

    def test_whole_channel_plans_outdated_and_skips_pinned(self):
        env = self.env()
        built = plan.build(env, {"kind": "upgrade", "targets": [], "packages": []})
        self.assertEqual(
            [a["key"] for a in built["actions"]],
            ["formula:can1357/tap/omp", "formula:jq", "cask:orca", "cask:win"],
        )
        self.assertEqual(
            built["observations"]["formula"]["outdated"], ["jq", "pinny", "can1357/tap/omp"]
        )

    def test_refusals(self):
        env = self.env()
        with self.assertRaisesRegex(plan.PlanError, "not declared"):
            plan.build(env, {"kind": "upgrade", "targets": ["cask:ghost"], "packages": []})
        with self.assertRaisesRegex(plan.PlanError, "pinned in Homebrew at 1.0"):
            plan.build(env, {"kind": "upgrade", "targets": ["formula:pinny"], "packages": []})

    def test_unread_publish_time_is_noted(self):
        def failing(path):
            raise RuntimeError("gh offline")

        env = self.env(gh_fn=failing)
        action = plan.build(env, {"kind": "upgrade", "targets": ["formula:jq"], "packages": []})[
            "actions"
        ][0]
        self.assertIsNone(action["published"])
        self.assertTrue(any("publish time not read" in note for note in action["notes"]))

    def test_rollback_of_a_homebrew_receipt_is_refused(self):
        state = self.root / "state"
        folder = state / "receipts" / "r-hb"
        folder.mkdir(parents=True)
        (folder / "receipt.json").write_text(
            json.dumps(
                {
                    "id": "r-hb",
                    "actions": [
                        {
                            "channel": "formula",
                            "name": "jq",
                            "from": "1.7",
                            "to": "1.8",
                            "state": {"installed": "1.7", "keg": "/opt/homebrew/Cellar/jq/1.7"},
                            "status": "ok",
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        env = self.env()
        with self.assertRaisesRegex(plan.PlanError, "replaced keg /opt/homebrew/Cellar/jq/1.7"):
            plan.build(env, {"kind": "rollback", "receipt": "r-hb"})
        (folder / "receipt.json").write_text(
            json.dumps(
                {
                    "id": "r-hb",
                    "actions": [
                        {"channel": "cask", "name": "orca", "from": "1", "to": "2", "status": "ok"}
                    ],
                }
            ),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(plan.PlanError, "no rollback offered for cask:orca"):
            plan.build(env, {"kind": "rollback", "receipt": "r-hb"})


class Helpers(unittest.TestCase):
    def test_app_bundles_from_artifacts(self):
        self.assertEqual(
            homebrew.app_bundles(
                [
                    {"app": ["Orca.app"], "target": "/Applications/Orca.app"},
                    {"app": ["Hermes Agent.app"], "target": "/Applications/Hermes Agent.app"},
                    {"app": ["Foo.app"], "target": "Bar Baz.app"},
                    {"app": ["NoTarget.app"]},
                    {"binary": [{"target": "/usr/local/bin/orca"}]},
                    {"uninstall": [{"delete": ["/Applications/AweSun.app"]}]},
                    {"pkg": ["quarto.pkg"]},
                ]
            ),
            [
                "/Applications/AweSun.app",
                "/Applications/Bar Baz.app",
                "/Applications/Hermes Agent.app",
                "/Applications/NoTarget.app",
                "/Applications/Orca.app",
            ],
        )

    def test_installed_version_info_and_commands(self):
        run = fake_run(
            {
                ("brew", "list", "--versions", "--formula", "jq"): (0, "jq 1.7 1.8\n", ""),
                ("brew", "list", "--versions", "--cask", "orca"): (0, "orca 1.4.1\n", ""),
                ("brew", "list", "--versions", "--formula", "gone"): (1, "", "No such formula"),
                ("brew", "info", "--json=v2", "--formula", "jq"): (
                    0,
                    json.dumps({"formulae": [JQ_INFO]}),
                    "",
                ),
                ("brew", "info", "--json=v2", "--formula", "none"): (0, '{"formulae": []}', ""),
            }
        )
        self.assertEqual(homebrew.installed_version("formula", "jq", run), "1.8")
        self.assertEqual(homebrew.installed_version("cask", "orca", run), "1.4.1")
        self.assertIsNone(homebrew.installed_version("formula", "gone", run))
        self.assertEqual(homebrew.info(run, "formula", "jq")["tap"], "homebrew/core")
        self.assertEqual(homebrew.info(run, "formula", "none"), {})
        self.assertEqual(
            homebrew.keg("/opt/homebrew/Cellar/", "can1357/tap/omp", "1.1"),
            "/opt/homebrew/Cellar/omp/1.1",
        )
        self.assertEqual(
            homebrew.upgrade_command("cask", "orca"), ["brew", "upgrade", "--cask", "orca"]
        )
        self.assertEqual(
            homebrew.cask_claims(
                {"artifacts": [{"binary": [{"target": "/usr/local/bin/orca"}]}]},
                {"apps": ["/Applications/Helper.app"]},
            ),
            ["/Applications/Helper.app", "/usr/local/bin/orca"],
        )


if __name__ == "__main__":
    unittest.main()
