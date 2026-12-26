"""Plan builders for npm globals, with the host replaced."""

import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from plan_fixtures import OLD, YOUNG, env_for

from toolchain_management import apply as applying
from toolchain_management import gates, plan, plan_upgrade
from toolchain_management.channels import npm


class NpmPlan(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)
        self.addCleanup(self.folder.cleanup)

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

        young = replace(env, run=run, fetch=lambda url: {"time": {"1.0.0": OLD, "2.0.0": YOUNG}})
        built = plan.build(young, {"kind": "upgrade", "targets": ["npm:oh"], "packages": []})
        self.assertEqual(seen, [npm.NO_AGE_ENV])
        (action,) = built["actions"]
        self.assertEqual(
            (action["key"], action["to"], action["published"]), ("npm:oh", "2.0.0", YOUNG)
        )
        self.assertEqual(action["advisories"], [])
        self.assertFalse(gates.age_ok(action, env.now, env.age_hours))
        self.assertEqual(action["env"], {"npm_config_min_release_age_exclude": "oh"})
        advised = replace(young, post=lambda url, payload: {"vulns": [{"id": "GHSA-1"}]})
        (with_advisory,) = plan.build(
            advised, {"kind": "upgrade", "targets": ["npm:oh"], "packages": []}
        )["actions"]
        self.assertEqual(with_advisory["advisories"], ["GHSA-1"])
        self.assertEqual(gates.age_ok(with_advisory, env.now, env.age_hours), False)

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

    def test_an_older_latest_plans_nothing(self):
        request = {"kind": "upgrade", "targets": ["npm:oh"], "packages": []}
        self.assertEqual(plan.build(self.npm_env(latest="0.9.0"), request)["actions"], [])
