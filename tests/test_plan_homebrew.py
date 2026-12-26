"""Plan builders for Homebrew formulae and casks, and the Homebrew helpers, with a fake host."""

import copy
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from plan_fixtures import OLD, env_for, fake_run

from toolchain_management import plan
from toolchain_management.channels import homebrew
from toolchain_management.plan_homebrew import CASK_ROLLBACK_NOTE, FORMULA_ROLLBACK_NOTE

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

    def test_a_plan_for_formulae_and_casks_reads_brew_outdated_once(self):
        env = self.env()
        inner, calls = env.run, []

        def run(cmd, timeout, env_vars=None):
            if list(cmd[:2]) == ["brew", "outdated"]:
                calls.append(list(cmd))
            return inner(cmd, timeout, env_vars)

        built = plan.build(
            replace(env, run=run),
            {"kind": "upgrade", "targets": ["formula:jq", "cask:orca"], "packages": []},
        )
        self.assertEqual([a["key"] for a in built["actions"]], ["formula:jq", "cask:orca"])
        self.assertEqual(len(calls), 1)

    def test_formula_upgrade_action(self):
        env = self.env()
        built = plan.build(env, {"kind": "upgrade", "targets": ["formula:jq"], "packages": []})
        (action,) = built["actions"]
        keg = "/opt/homebrew/Cellar/jq/1.7"
        self.assertEqual(
            (action["channel"], action["key"], action["from"], action["to"]),
            ("formula", "formula:jq", "1.7", "1.8"),
        )
        self.assertEqual(action["commands"], [["brew", "upgrade", "--formula", "jq"]])
        self.assertEqual(action["published"], OLD)
        self.assertEqual(action["in_use_paths"], [keg])
        self.assertEqual(action["in_use_lsof"], [keg])
        self.assertEqual(action["verify"], {"installed": "1.8", "name": "jq", "kind": "formula"})
        self.assertEqual(action["before"]["state"], {"installed": "1.7", "keg": keg})
        self.assertEqual(action["rollback"], {"offered": True, "note": FORMULA_ROLLBACK_NOTE})
        self.assertIn(FORMULA_ROLLBACK_NOTE, action["notes"])
        self.assertIn("note: rollback offered while the replaced keg stays", plan.report(built))

    def test_cask_upgrade_action_names_its_bundles(self):
        env = self.env()
        built = plan.build(env, {"kind": "upgrade", "targets": ["cask:orca"], "packages": []})
        (action,) = built["actions"]
        self.assertEqual(action["commands"], [["brew", "upgrade", "--cask", "orca"]])
        self.assertEqual(action["rollback"], {"offered": False, "note": CASK_ROLLBACK_NOTE})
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

    def test_a_named_cask_outside_outdated(self):
        def named(installed):
            info = json.dumps({"casks": [{"token": "orca", "installed": installed}]})
            env = self.env(
                extra={
                    ("brew", "outdated", "--json=v2"): (0, "{}", ""),
                    ("brew", "info", "--json=v2", "--cask", "orca"): (0, info, ""),
                }
            )
            return plan.build(env, {"kind": "upgrade", "targets": ["cask:orca"], "packages": []})

        self.assertEqual(
            named("1.4.0")["held"], {"cask:orca": plan.NOTHING_LISTED + plan.MAY_HIDE["cask"]}
        )
        with self.assertRaisesRegex(plan.PlanError, "cask:orca is declared but not installed"):
            named(None)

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

    def digest(self, targets, outdated=OUTDATED):
        extra = {("brew", "outdated", "--json=v2"): (0, json.dumps(outdated), "")}
        request = {"kind": "upgrade", "targets": targets, "packages": []}
        return plan.build(self.env(extra=extra), request)["digest"]

    def test_only_what_a_plan_moves_makes_it_stale(self):
        other, target, dependent = (copy.deepcopy(OUTDATED) for _ in range(3))
        other["formulae"][2]["current_version"] = "1.2"
        other["casks"].append(
            {"name": "new", "installed_versions": ["1.0"], "current_version": "1.1"}
        )
        dependent["formulae"].append(
            {"name": "wget", "installed_versions": ["1.0"], "current_version": "1.1"}
        )
        target["formulae"][0]["current_version"] = "1.9"
        self.assertEqual(self.digest(["formula:jq"]), self.digest(["formula:jq"], other))
        self.assertEqual(self.digest(["cask:orca"]), self.digest(["cask:orca"], other))
        self.assertNotEqual(self.digest(["formula:jq"]), self.digest(["formula:jq"], target))
        # brew upgrade also moves outdated dependents, so another outdated formula is not unrelated.
        self.assertNotEqual(self.digest(["formula:jq"]), self.digest(["formula:jq"], dependent))
        self.assertNotEqual(self.digest([]), self.digest([], other))

    def test_the_publish_time_is_read_at_the_tap_commit_brew_knows(self):
        paths = []

        def gh_at(path):
            paths.append(path)
            return gh(path)

        info = {**JQ_INFO, "tap_git_head": "f00d"}
        extra = {
            ("brew", "info", "--json=v2", "--formula", "jq"): (
                0,
                json.dumps({"formulae": [info]}),
                "",
            )
        }
        env = self.env(extra=extra, gh_fn=gh_at)
        plan.build(env, {"kind": "upgrade", "targets": ["formula:jq"], "packages": []})
        self.assertEqual(
            paths[0],
            "repos/Homebrew/homebrew-core/commits?path=Formula/j/jq.rb&per_page=1&sha=f00d",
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

    def receipt(self, action):
        folder = self.root / "state" / "receipts" / "r-hb"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "receipt.json").write_text(
            json.dumps({"id": "r-hb", "actions": [action]}), encoding="utf-8"
        )

    def test_formula_rollback_replays_the_kept_keg(self):
        keg = self.root / "Cellar" / "jq" / "1.7"
        keg.mkdir(parents=True)
        self.receipt(
            {
                "channel": "formula",
                "name": "jq",
                "from": "1.7",
                "to": "1.8",
                "state": {"installed": "1.7", "keg": str(keg)},
                "status": "ok",
            }
        )
        built = plan.build(self.env(), {"kind": "rollback", "receipt": "r-hb"})
        (action,) = built["actions"]
        newer = str(keg.parent / "1.8")
        self.assertEqual(
            (action["channel"], action["kind"], action["key"], action["from"], action["to"]),
            ("formula", "rollback", "formula:jq", "1.8", "1.7"),
        )
        self.assertEqual(
            action["commands"],
            [
                ["brew", "uninstall", "--ignore-dependencies", "--formula", "jq"],
                ["brew", "link", "jq"],
            ],
        )
        self.assertEqual(action["verify"], {"installed": "1.7", "name": "jq", "kind": "formula"})
        self.assertEqual(action["in_use_paths"], [str(keg), newer])
        self.assertEqual(action["in_use_lsof"], [str(keg), newer])
        self.assertEqual(action["before"], {"files": {}, "state": {"installed": "1.8"}})
        self.assertTrue(any("stay installed" in note for note in action["notes"]))
        text = plan.report(built)
        self.assertEqual(text.count("      command: "), 2)
        self.assertIn("brew uninstall --ignore-dependencies --formula jq", text)
        self.assertIn("brew link jq", text)

    def test_formula_rollback_refuses_a_missing_keg(self):
        self.receipt(
            {
                "channel": "formula",
                "name": "jq",
                "from": "1.7",
                "to": "1.8",
                "state": {"installed": "1.7", "keg": "/opt/homebrew/Cellar/jq/1.7"},
                "status": "ok",
            }
        )
        with self.assertRaisesRegex(
            plan.PlanError, "replaced keg /opt/homebrew/Cellar/jq/1.7 is gone"
        ):
            plan.build(self.env(), {"kind": "rollback", "receipt": "r-hb"})

    def test_rollback_refuses_a_receipt_without_a_keg_or_with_a_cask(self):
        self.receipt(
            {
                "channel": "formula",
                "name": "jq",
                "from": "1.7",
                "to": "1.8",
                "state": {"installed": "1.7"},
                "status": "ok",
            }
        )
        with self.assertRaisesRegex(plan.PlanError, "records no replaced keg"):
            plan.build(self.env(), {"kind": "rollback", "receipt": "r-hb"})
        self.receipt({"channel": "cask", "name": "orca", "from": "1", "to": "2", "status": "ok"})
        with self.assertRaisesRegex(
            plan.PlanError, "no rollback offered for cask:orca: Homebrew keeps no previous copy"
        ):
            plan.build(self.env(), {"kind": "rollback", "receipt": "r-hb"})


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
                ("brew", "info", "--json=v2", "--formula", "jq"): (
                    0,
                    json.dumps(
                        {
                            "formulae": [
                                {
                                    **JQ_INFO,
                                    "installed": [{"version": "1.7"}, {"version": "1.8"}],
                                }
                            ]
                        }
                    ),
                    "",
                ),
                ("brew", "info", "--json=v2", "--cask", "orca"): (
                    0,
                    json.dumps({"casks": [{**ORCA_INFO, "installed": "1.4.1"}]}),
                    "",
                ),
                ("brew", "info", "--json=v2", "--cask", "nothere"): (
                    0,
                    json.dumps({"casks": [{**ORCA_INFO, "installed": None}]}),
                    "",
                ),
                ("brew", "info", "--json=v2", "--formula", "gone"): (
                    1,
                    "",
                    "No available formula",
                ),
                ("brew", "info", "--json=v2", "--formula", "none"): (0, '{"formulae": []}', ""),
            }
        )
        self.assertEqual(homebrew.installed_version("formula", "jq", run), "1.8")
        self.assertEqual(homebrew.installed_version("cask", "orca", run), "1.4.1")
        self.assertIsNone(homebrew.installed_version("cask", "nothere", run))
        self.assertIsNone(homebrew.installed_version("formula", "gone", run))
        self.assertIsNone(homebrew.installed_version("formula", "none", run))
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
            homebrew.uninstall_command("jq"),
            ["brew", "uninstall", "--ignore-dependencies", "--formula", "jq"],
        )
        self.assertEqual(homebrew.link_command("jq"), ["brew", "link", "jq"])
        self.assertEqual(
            homebrew.cask_claims(
                {"artifacts": [{"binary": [{"target": "/usr/local/bin/orca"}]}]},
                {"apps": ["/Applications/Helper.app"]},
            ),
            ["/Applications/Helper.app", "/usr/local/bin/orca"],
        )


if __name__ == "__main__":
    unittest.main()
