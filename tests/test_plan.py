"""Plan builders for uv: upgrade closure, package-only moves, advisories, refusals, rollback."""

import json
from pathlib import Path

from plan_fixtures import OLD, YOUNG, UvCase, env_for
from support import toml_value

from toolchain_management import plan


class UvPlan(UvCase):
    def test_upgrade_moves_the_tool_and_records_closure(self):
        env = env_for(
            self.root,
            {"uv": [{"name": "alpha", "extras": ["mcp"]}]},
            replies=self.replies,
            writes=self.writes,
        )
        built = plan.build(env, {"kind": "upgrade", "targets": ["uv:alpha"], "packages": []})
        (action,) = built["actions"]
        self.assertEqual((action["from"], action["to"]), ("1.0.0", "2.0.0"))
        self.assertEqual(action["closure"], [{"name": "alpha", "from": "1.0.0", "to": "2.0.0"}])
        self.assertEqual(action["published"], OLD)
        self.assertEqual(action["verify"]["requirement"], "alpha[mcp]==2.0.0")
        self.assertEqual(action["in_use_paths"], [str(self.tools_dir / "alpha")])
        self.assertIn("uv/alpha/uv-receipt.toml", action["before"]["files"])
        self.assertEqual(
            action["commands"][0],
            [
                "uv",
                "tool",
                "install",
                "--force",
                "alpha[mcp]==2.0.0",
                "--constraints",
                str(
                    env.state_dir
                    / "plans"
                    / "work"
                    / plan.sha(
                        plan.canonical({"kind": "upgrade", "targets": ["uv:alpha"], "packages": []})
                    )[:16]
                    / "uv-alpha-pins.txt"
                ),
                "--python",
                "/usr/bin/python3",
                "--link-mode",
                "clone",
                "--exclude-newer",
                "24h",
            ],
        )
        again = plan.build(env, {"kind": "upgrade", "targets": ["uv:alpha"], "packages": []})
        self.assertEqual(again["digest"], built["digest"])
        path = plan.write(env, built)
        self.assertEqual(json.loads(path.read_text())["digest"], built["digest"])
        text = plan.report(built, path)
        self.assertIn("  upgrade uv:alpha: 1.0.0 -> 2.0.0, published", text)
        self.assertIn("command: uv tool install", text)

    def test_all_outdated_and_package_only_move(self):
        env = env_for(
            self.root,
            {"uv": [{"name": "alpha", "extras": ["mcp"], "moves_with": ["beta"]}]},
            replies=self.replies,
            writes=self.writes,
        )
        every = plan.build(env, {"kind": "upgrade", "targets": [], "packages": []})
        self.assertEqual([a["key"] for a in every["actions"]], ["uv:alpha"])
        pinned = plan.build(env, {"kind": "upgrade", "targets": ["uv:alpha"], "packages": ["beta"]})
        self.assertEqual(
            pinned["actions"][0]["closure"], [{"name": "alpha", "from": "1.0.0", "to": "2.0.0"}]
        )
        self.assertIn("-P", self.commands[-1])
        self.assertIn("beta", self.commands[-1])

    def test_moves_with_unpins_a_pinned_requirement_and_installs_its_resolved_version(self):
        self.receipt.write_text(
            "[tool]\nrequirements = "
            + toml_value(
                [
                    {"name": "alpha", "extras": ["mcp"], "specifier": "==1.0.0"},
                    {"name": "beta", "specifier": "==1.0.0"},
                ]
            )
            + '\npython = "/usr/bin/python3"\n[tool.options]\nlink-mode = "clone"\n',
            encoding="utf-8",
        )

        def compile(cmd):
            self.commands.append(list(cmd))
            pins = Path(cmd[cmd.index("-o") + 1])
            pins.write_text("# via alpha\nbeta==1.1.0\nalpha==2.0.0\n", encoding="utf-8")
            return 0, "", ""

        env = env_for(
            self.root,
            {"uv": [{"name": "alpha", "extras": ["mcp"], "moves_with": ["beta"]}]},
            replies=self.replies,
            writes={("uv", "pip", "compile"): compile},
        )
        built = plan.build(env, {"kind": "upgrade", "targets": ["uv:alpha"], "packages": []})
        (action,) = built["actions"]
        self.assertEqual(
            action["closure"],
            [
                {"name": "alpha", "from": "1.0.0", "to": "2.0.0"},
                {"name": "beta", "from": "1.0.0", "to": "1.1.0"},
            ],
        )
        req_in = Path(self.commands[-1][3])
        self.assertEqual(req_in.read_text(encoding="utf-8"), "alpha[mcp]\nbeta\n")
        command = action["commands"][0]
        self.assertIn("alpha[mcp]==2.0.0", command)
        self.assertEqual(command[command.index("--with") + 1], "beta==1.1.0")
        self.assertNotIn("beta==1.0.0", command)
        self.assertEqual(
            action["catalog_followup"],
            {
                "file": "catalog/tools.toml",
                "key": "uv:alpha",
                "spec": "==2.0.0",
                "with": ["beta==1.1.0"],
            },
        )

    def test_catalog_followup_is_none_when_the_catalog_already_matches(self):
        env = env_for(
            self.root,
            {"uv": [{"name": "alpha", "extras": ["mcp"], "spec": "==2.0.0"}]},
            replies=self.replies,
            writes=self.writes,
        )
        built = plan.build(env, {"kind": "upgrade", "targets": ["uv:alpha"], "packages": []})
        self.assertIsNone(built["actions"][0]["catalog_followup"])

    def test_young_target_asks_osv_and_records_advisories(self):
        def young(url):
            return {"urls": [{"upload_time_iso_8601": YOUNG if "/2.0.0/" in url else OLD}]}

        asked = []
        env = env_for(
            self.root,
            {"uv": [{"name": "alpha"}]},
            replies=self.replies,
            writes=self.writes,
            post=lambda url, payload: asked.append(payload) or {"vulns": [{"id": "PYSEC-1"}]},
            fetch=young,
        )
        built = plan.build(env, {"kind": "upgrade", "targets": ["uv:alpha"], "packages": []})
        self.assertEqual(built["actions"][0]["advisories"], ["PYSEC-1"])
        self.assertEqual(asked[0]["package"], {"name": "alpha", "ecosystem": "PyPI"})
        failing = env_for(
            self.root,
            {"uv": [{"name": "alpha"}]},
            replies=self.replies,
            writes=self.writes,
            post=lambda url, payload: (_ for _ in ()).throw(OSError("offline")),
            fetch=young,
        )
        noted = plan.build(failing, {"kind": "upgrade", "targets": ["uv:alpha"], "packages": []})
        self.assertTrue(any("advisory query failed" in n for n in noted["actions"][0]["notes"]))

    def test_rollback_with_an_unreadable_saved_receipt_is_refused(self):
        folder = self.root / "state" / "receipts" / "r1"
        (folder / "before" / "uv" / "alpha").mkdir(parents=True)
        (folder / "before" / "uv" / "alpha" / "uv-receipt.toml").write_text(
            "[tool\n", encoding="utf-8"
        )
        (folder / "before" / "uv" / "alpha" / "freeze.txt").write_text(
            "alpha==1.0.0\n", encoding="utf-8"
        )
        (folder / "receipt.json").write_text(
            json.dumps(
                {
                    "id": "r1",
                    "status": "ok",
                    "actions": [
                        {
                            "channel": "uv",
                            "kind": "upgrade",
                            "key": "uv:alpha",
                            "name": "alpha",
                            "from": "1.0.0",
                            "to": "2.0.0",
                            "status": "ok",
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        env = env_for(
            self.root, {"uv": [{"name": "alpha"}]}, replies=self.replies, writes=self.writes
        )
        with self.assertRaisesRegex(
            plan.PlanError, "saved uv-receipt.toml of alpha cannot be read"
        ):
            plan.build(env, {"kind": "rollback", "receipt": "r1"})

    def test_unreadable_receipt_is_refused(self):
        self.receipt.write_text("[tool\n", encoding="utf-8")
        env = env_for(
            self.root, {"uv": [{"name": "alpha"}]}, replies=self.replies, writes=self.writes
        )
        with self.assertRaisesRegex(plan.PlanError, "unreadable uv-receipt.toml"):
            plan.build(env, {"kind": "upgrade", "targets": ["uv:alpha"], "packages": []})

    def test_receipt_without_the_tools_own_requirement_is_refused(self):
        self.receipt.write_text(
            "[tool]\nrequirements = " + toml_value([{"name": "beta"}]) + "\n", encoding="utf-8"
        )
        env = env_for(
            self.root, {"uv": [{"name": "alpha"}]}, replies=self.replies, writes=self.writes
        )
        with self.assertRaisesRegex(plan.PlanError, "no requirement of its own"):
            plan.build(env, {"kind": "upgrade", "targets": ["uv:alpha"], "packages": []})

    def test_newest_younger_than_age_waits_with_no_action(self):
        env = env_for(
            self.root,
            {"uv": [{"name": "alpha", "extras": ["mcp"]}]},
            replies=self.replies,
            writes=self.compile_pins("1.0.0"),
        )
        every = plan.build(env, {"kind": "upgrade", "targets": [], "packages": []})
        named = plan.build(env, {"kind": "upgrade", "targets": ["uv:alpha"], "packages": []})
        self.assertEqual((every["actions"], named["actions"]), ([], []))
        self.assertEqual(Path(self.commands[-1][3]).read_text(encoding="utf-8"), "alpha[mcp]\n")

    def test_newest_younger_than_age_moves_to_the_newest_allowed(self):
        env = env_for(
            self.root,
            {"uv": [{"name": "alpha"}]},
            replies=self.replies,
            writes=self.compile_pins("1.5.0"),
        )
        built = plan.build(env, {"kind": "upgrade", "targets": ["uv:alpha"], "packages": []})
        (action,) = built["actions"]
        self.assertEqual((action["from"], action["to"]), ("1.0.0", "1.5.0"))
        self.assertIn("alpha==1.5.0", action["commands"][0])
        self.assertEqual(action["verify"]["requirement"], "alpha==1.5.0")

    def test_installed_younger_than_age_is_not_moved_back(self):
        def fetch(url):
            return {"urls": [{"upload_time_iso_8601": YOUNG if "/1.0.0/" in url else OLD}]}

        env = env_for(
            self.root,
            {"uv": [{"name": "alpha"}]},
            replies=self.replies,
            writes=self.compile_pins("0.9.0"),
            fetch=fetch,
        )
        built = plan.build(env, {"kind": "upgrade", "targets": ["uv:alpha"], "packages": []})
        self.assertEqual(built["actions"], [])

    def test_refusals(self):
        (self.root / "catalog").mkdir(exist_ok=True)
        (self.root / "catalog" / "vendor").mkdir(exist_ok=True)
        (self.root / "catalog" / "vendor" / "a.whl").write_text("wheel", encoding="utf-8")
        env = env_for(
            self.root,
            {
                "uv": [
                    {"name": "alpha"},
                    {"name": "local", "path": "vendor/a.whl"},
                    {"name": "absent"},
                ]
            },
            replies=self.replies,
            writes=self.writes,
        )
        for request, pattern in [
            ({"kind": "upgrade", "targets": ["alpha"], "packages": []}, "<channel>:<name>"),
            ({"kind": "upgrade", "targets": ["tap:x"], "packages": []}, "<channel>:<name>"),
            ({"kind": "upgrade", "targets": ["uv:unknown"], "packages": []}, "not declared"),
            ({"kind": "upgrade", "targets": ["uv:absent"], "packages": []}, "not installed"),
            (
                {"kind": "upgrade", "targets": ["uv:alpha"], "packages": ["ghost"]},
                "no package ghost",
            ),
            (
                {"kind": "upgrade", "targets": [], "packages": ["beta"]},
                "--package needs an explicit uv target",
            ),
        ]:
            with self.subTest(request=request), self.assertRaisesRegex(plan.PlanError, pattern):
                plan.build(env, request)
        with self.assertRaisesRegex(plan.PlanError, "local path"):
            plan.build(env, {"kind": "upgrade", "targets": ["uv:local"], "packages": []})

    def test_rollback_replays_the_saved_receipt(self):
        state = self.root / "state"
        folder = state / "receipts" / "r1"
        (folder / "before" / "uv" / "alpha").mkdir(parents=True)
        saved = (
            "[tool]\nrequirements = "
            + toml_value([{"name": "alpha", "specifier": "==1.0.0"}])
            + "\nconstraints = "
            + toml_value([{"name": "beta", "specifier": "==1.0.0"}])
            + '\npython = "/usr/bin/python3"\n[tool.options]\nlink-mode = "clone"\n'
        )
        (folder / "before" / "uv" / "alpha" / "uv-receipt.toml").write_text(saved, encoding="utf-8")
        (folder / "before" / "uv" / "alpha" / "freeze.txt").write_text(
            "alpha==1.0.0\nbeta==1.0.0\n", encoding="utf-8"
        )
        (folder / "receipt.json").write_text(
            json.dumps(
                {
                    "id": "r1",
                    "status": "ok",
                    "actions": [
                        {
                            "channel": "uv",
                            "kind": "upgrade",
                            "key": "uv:alpha",
                            "name": "alpha",
                            "from": "1.0.0",
                            "to": "2.0.0",
                            "status": "ok",
                        },
                        {
                            "channel": "uv",
                            "kind": "upgrade",
                            "key": "uv:late",
                            "name": "late",
                            "from": "1",
                            "to": "2",
                            "status": "not_run",
                        },
                    ],
                }
            ),
            encoding="utf-8",
        )
        env = env_for(
            self.root, {"uv": [{"name": "alpha"}]}, replies=self.replies, writes=self.writes
        )
        built = plan.build(env, {"kind": "rollback", "receipt": "r1"})
        self.assertEqual(built["observations"]["rollback"], {"receipt": "r1", "status": "ok"})
        (action,) = built["actions"]
        self.assertEqual(
            (action["kind"], action["from"], action["to"]), ("rollback", "2.0.0", "1.0.0")
        )
        self.assertEqual(action["verify"]["receipt_sha256"], plan.sha(saved))
        self.assertEqual(action["verify"]["freeze_sha256"], plan.sha("alpha==1.0.0\nbeta==1.0.0\n"))
        self.assertIn("--constraints", action["commands"][0])
        self.assertIn("alpha==1.0.0", action["commands"][0])
        with self.assertRaisesRegex(plan.PlanError, "cannot be read"):
            plan.build(env, {"kind": "rollback", "receipt": "nope"})

    def test_missing_receipt_python_leaves_the_choice_to_uv(self):
        gone = "/nonexistent/Cellar/python@3.14/3.14.10/bin/python3.14"
        self.receipt.write_text(
            "[tool]\nrequirements = "
            + toml_value([{"name": "alpha", "specifier": "==1.0.0"}])
            + f'\npython = "{gone}"\n[tool.options]\nlink-mode = "clone"\n',
            encoding="utf-8",
        )
        env = env_for(
            self.root,
            {"uv": [{"name": "alpha"}]},
            replies=self.replies,
            writes=self.compile_pins("2.0.0"),
        )
        action = plan.build(env, {"kind": "upgrade", "targets": ["uv:alpha"], "packages": []})[
            "actions"
        ][0]
        self.assertNotIn("--python", action["commands"][0])
        self.assertTrue(any(gone in note and "uv chooses" in note for note in action["notes"]))

    def test_rollback_without_the_recorded_python_compares_pins_not_receipt_bytes(self):
        state = self.root / "state"
        folder = state / "receipts" / "r3"
        (folder / "before" / "uv" / "alpha").mkdir(parents=True)
        gone = "/nonexistent/Cellar/python@3.14/3.14.10/bin/python3.14"
        saved = (
            "[tool]\nrequirements = "
            + toml_value([{"name": "alpha", "specifier": "==1.0.0"}])
            + f'\npython = "{gone}"\n'
        )
        (folder / "before" / "uv" / "alpha" / "uv-receipt.toml").write_text(saved, encoding="utf-8")
        (folder / "before" / "uv" / "alpha" / "freeze.txt").write_text(
            "alpha==1.0.0\n", encoding="utf-8"
        )
        (folder / "receipt.json").write_text(
            json.dumps(
                {
                    "id": "r3",
                    "status": "ok",
                    "actions": [
                        {
                            "channel": "uv",
                            "name": "alpha",
                            "from": "1.0.0",
                            "to": "2.0.0",
                            "status": "ok",
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        env = env_for(
            self.root, {"uv": [{"name": "alpha"}]}, replies=self.replies, writes=self.writes
        )
        action = plan.build(env, {"kind": "rollback", "receipt": "r3"})["actions"][0]
        self.assertNotIn("--python", action["commands"][0])
        self.assertTrue(any(gone in note and "uv chooses" in note for note in action["notes"]))
        self.assertNotIn("receipt_sha256", action["verify"])
        self.assertEqual(action["verify"]["requirement"], "alpha==1.0.0")
        self.assertEqual(action["verify"]["pins_sha256"], plan.sha("alpha==1.0.0"))

    def test_unpinned_receipt_rollback_says_it_cannot_be_byte_exact(self):
        state = self.root / "state"
        folder = state / "receipts" / "r2"
        (folder / "before" / "uv" / "alpha").mkdir(parents=True)
        (folder / "before" / "uv" / "alpha" / "uv-receipt.toml").write_text(
            "[tool]\nrequirements = " + toml_value([{"name": "alpha", "extras": ["mcp"]}]) + "\n",
            encoding="utf-8",
        )
        (folder / "before" / "uv" / "alpha" / "freeze.txt").write_text(
            "alpha==2.0.0\n", encoding="utf-8"
        )
        (folder / "receipt.json").write_text(
            json.dumps(
                {
                    "id": "r2",
                    "actions": [
                        {
                            "channel": "uv",
                            "name": "alpha",
                            "from": "1.0.0",
                            "to": "2.0.0",
                            "status": "ok",
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        env = env_for(
            self.root, {"uv": [{"name": "alpha"}]}, replies=self.replies, writes=self.writes
        )
        action = plan.build(env, {"kind": "rollback", "receipt": "r2"})["actions"][0]
        self.assertTrue(any("has no constraints" in note for note in action["notes"]))
        self.assertNotIn("--constraints", action["commands"][0])
