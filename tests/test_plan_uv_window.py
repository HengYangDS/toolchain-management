"""Plan builders for uv: the release-age window's edge cases, named-package moves and rollback."""

import json
from pathlib import Path

from plan_fixtures import UvCase, env_for
from support import toml_value

from toolchain_management import plan


class UvWindow(UvCase):
    def test_unread_installed_upload_time_is_not_moved_back(self):
        def fetch(url):
            raise OSError("offline")

        env = env_for(
            self.root,
            {"uv": [{"name": "alpha"}]},
            replies=self.replies,
            writes=self.compile_pins("0.9.0"),
            fetch=fetch,
        )
        built = plan.build(env, {"kind": "upgrade", "targets": ["uv:alpha"], "packages": []})
        self.assertEqual(built["actions"], [])

    def test_named_packages_move_when_the_window_holds_the_tool(self):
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
        seen = []

        def compile(cmd):
            self.commands.append(list(cmd))
            seen.append(Path(cmd[3]).read_text(encoding="utf-8"))
            Path(cmd[cmd.index("-o") + 1]).write_text(
                "# via alpha\nbeta==1.1.0\nalpha==1.0.0\n", encoding="utf-8"
            )
            return 0, "", ""

        env = env_for(
            self.root,
            {"uv": [{"name": "alpha", "extras": ["mcp"], "moves_with": ["beta"]}]},
            replies=self.replies,
            writes={("uv", "pip", "compile"): compile},
        )
        built = plan.build(env, {"kind": "upgrade", "targets": ["uv:alpha"], "packages": ["beta"]})
        (action,) = built["actions"]
        self.assertEqual((action["from"], action["to"]), ("1.0.0", "1.0.0"))
        self.assertEqual(action["closure"], [{"name": "beta", "from": "1.0.0", "to": "1.1.0"}])
        self.assertEqual(seen, ["alpha[mcp]\nbeta\n", "alpha[mcp]==1.0.0\nbeta\n"])
        first, second = self.commands[-2:]
        self.assertIn("alpha", first)
        self.assertNotIn("alpha", second)
        self.assertIn("beta", second)
        command = action["commands"][0]
        self.assertEqual(command[4], "alpha[mcp]==1.0.0")
        self.assertEqual(command[command.index("--with") + 1], "beta==1.1.0")
        self.assertTrue(any("moves only the named packages" in n for n in action["notes"]))

    def test_named_package_pinned_by_a_range_keeps_its_range(self):
        self.receipt.write_text(
            "[tool]\nrequirements = "
            + toml_value(
                [
                    {"name": "alpha", "extras": ["mcp"], "specifier": "==1.0.0"},
                    {"name": "beta", "specifier": ">=1.0,<2"},
                ]
            )
            + '\npython = "/usr/bin/python3"\n[tool.options]\nlink-mode = "clone"\n',
            encoding="utf-8",
        )

        def compile(cmd):
            self.commands.append(list(cmd))
            Path(cmd[cmd.index("-o") + 1]).write_text(
                "# via alpha\nbeta==1.1.0\nalpha==2.0.0\n", encoding="utf-8"
            )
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
            Path(self.commands[-1][3]).read_text(encoding="utf-8"), "alpha[mcp]\nbeta>=1.0,<2\n"
        )
        command = action["commands"][0]
        self.assertEqual(command[command.index("--with") + 1], "beta>=1.0,<2")
        self.assertNotIn("beta==1.1.0", command)
        self.assertIn({"name": "beta", "from": "1.0.0", "to": "1.1.0"}, action["closure"])
        self.assertEqual(action["catalog_followup"]["with"], ["beta>=1.0,<2"])

    def test_carried_package_missing_from_the_compile_output_is_refused(self):
        self.receipt.write_text(
            "[tool]\nrequirements = "
            + toml_value(
                [
                    {"name": "alpha", "extras": ["mcp"], "specifier": "==1.0.0"},
                    {"name": "beta", "extras": ["cli"], "specifier": "==1.0.0"},
                ]
            )
            + '\npython = "/usr/bin/python3"\n[tool.options]\nlink-mode = "clone"\n',
            encoding="utf-8",
        )

        def compile(cmd):
            self.commands.append(list(cmd))
            Path(cmd[cmd.index("-o") + 1]).write_text(
                "# via alpha\nbeta[cli]==1.1.0\nalpha==2.0.0\n", encoding="utf-8"
            )
            return 0, "", ""

        env = env_for(
            self.root,
            {"uv": [{"name": "alpha", "extras": ["mcp"], "moves_with": ["beta"]}]},
            replies=self.replies,
            writes={("uv", "pip", "compile"): compile},
        )
        with self.assertRaisesRegex(plan.PlanError, r"not beta==<version>"):
            plan.build(env, {"kind": "upgrade", "targets": ["uv:alpha"], "packages": []})

    def package_only_plan(self, specifier, compile_pins):
        requirements = [{"name": "alpha", "extras": ["mcp"]}]
        if specifier:
            requirements[0]["specifier"] = specifier
        requirements.append({"name": "beta", "specifier": "==1.0.0"})
        self.receipt.write_text(
            "[tool]\nrequirements = "
            + toml_value(requirements)
            + '\npython = "/usr/bin/python3"\n[tool.options]\nlink-mode = "clone"\n',
            encoding="utf-8",
        )

        def compile(cmd):
            self.commands.append(list(cmd))
            Path(cmd[cmd.index("-o") + 1]).write_text(
                f"# via alpha\nbeta==1.1.0\nalpha=={compile_pins}\n", encoding="utf-8"
            )
            return 0, "", ""

        replies = dict(self.replies)
        replies[("uv", "tool", "list", "--outdated")] = (0, "", "")
        env = env_for(
            self.root,
            {"uv": [{"name": "alpha", "extras": ["mcp"]}]},
            replies=replies,
            writes={("uv", "pip", "compile"): compile},
        )
        return plan.build(env, {"kind": "upgrade", "targets": ["uv:alpha"], "packages": ["beta"]})

    def test_catalog_followup_keeps_the_receipt_specifier_when_only_packages_move(self):
        built = self.package_only_plan("<2", "1.0.0")
        self.assertEqual(
            built["actions"][0]["catalog_followup"],
            {
                "file": "catalog/tools.toml",
                "key": "uv:alpha",
                "spec": "<2",
                "with": ["beta==1.1.0"],
            },
        )

    def test_catalog_followup_spec_is_null_when_the_receipt_has_no_specifier(self):
        built = self.package_only_plan("", "1.0.0")
        self.assertEqual(
            built["actions"][0]["catalog_followup"],
            {
                "file": "catalog/tools.toml",
                "key": "uv:alpha",
                "spec": None,
                "with": ["beta==1.1.0"],
            },
        )

    def test_rollback_replays_with_requirements_after_the_tool(self):
        folder = self.root / "state" / "receipts" / "r3"
        (folder / "before" / "uv" / "alpha").mkdir(parents=True)
        saved = (
            "[tool]\nrequirements = "
            + toml_value(
                [
                    {"name": "extra", "specifier": "==1.0.0"},
                    {"name": "alpha", "specifier": "==1.0.0"},
                ]
            )
            + '\npython = "/usr/bin/python3"\n'
        )
        (folder / "before" / "uv" / "alpha" / "uv-receipt.toml").write_text(saved, encoding="utf-8")
        (folder / "before" / "uv" / "alpha" / "freeze.txt").write_text(
            "alpha==1.0.0\nextra==1.0.0\n", encoding="utf-8"
        )
        (folder / "receipt.json").write_text(
            json.dumps(
                {
                    "id": "r3",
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
        built = plan.build(env, {"kind": "rollback", "receipt": "r3"})
        self.assertEqual(
            built["actions"][0]["commands"][0][:8],
            [
                "uv",
                "tool",
                "install",
                "--force",
                "alpha==1.0.0",
                "--with",
                "extra==1.0.0",
                "--python",
            ],
        )
