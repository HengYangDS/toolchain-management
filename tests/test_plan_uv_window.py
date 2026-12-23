"""Plan builders for uv: the release-age window's edge cases, named-package moves and rollback."""

import json
from datetime import timedelta
from pathlib import Path

from plan_fixtures import NOW, UvCase, env_for
from support import toml_value

from toolchain_management import apply as applying
from toolchain_management import plan


class UvWindow(UvCase):
    def test_a_withdrawn_installed_release_moves_forward_only(self):
        """PyPI answers for no release; uv selects an older or a newer one."""
        for version, targets in (("0.9.0", []), ("2.0.0", ["2.0.0"])):
            with self.subTest(version=version):
                env = env_for(
                    self.root,
                    {"uv": [{"name": "alpha"}]},
                    replies=self.replies,
                    writes=self.compile_pins(version),
                    fetch=self.fetch_age(None),
                )
                request = {"kind": "upgrade", "targets": ["uv:alpha"], "packages": []}
                self.assertEqual([a["to"] for a in plan.build(env, request)["actions"]], targets)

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

    def fetch_age(self, hours):
        """A PyPI whose every release is `hours` old; None when it does not answer."""

        def fetch(url):
            if hours is None:
                raise OSError("offline")
            uploaded = (NOW - timedelta(hours=hours)).isoformat()
            return {"urls": [{"upload_time_iso_8601": uploaded}]}

        return fetch

    def plan_named(self, tool_versions, beta="1.0.0", named="beta", age=48, moves_with=()):
        """Plan `--package <named>` while each compile resolves alpha to the next version given."""
        versions = iter(tool_versions)
        self.starts = []

        def compile(cmd):
            self.commands.append(list(cmd))
            pins = Path(cmd[cmd.index("-o") + 1])
            self.starts.append(pins.read_text(encoding="utf-8"))
            pins.write_text(f"beta=={beta}\nalpha=={next(versions)}\n", encoding="utf-8")
            return 0, "", ""

        env = env_for(
            self.root,
            {"uv": [{"name": "alpha", "extras": ["mcp"], "moves_with": list(moves_with)}]},
            replies=self.replies,
            writes={("uv", "pip", "compile"): compile},
            fetch=self.fetch_age(age),
        )
        return plan.build(env, {"kind": "upgrade", "targets": ["uv:alpha"], "packages": [named]})

    def test_nothing_is_reinstalled_when_the_window_holds_the_named_package_too(self):
        for named in ("beta", "alpha"):
            with self.subTest(named=named):
                built = self.plan_named(["1.0.0", "1.0.0"], named=named)
                self.assertEqual(built["actions"], [])
                self.assertIn("; uv resolves nothing newer for the named", plan.report(built))

    def test_a_named_package_moves_while_uv_selects_only_an_older_tool(self):
        built = self.plan_named(["0.9.0", "1.0.0"], beta="1.1.0", age=None)
        (action,) = built["actions"]
        self.assertEqual((action["from"], action["to"]), ("1.0.0", "1.0.0"))
        self.assertEqual(action["closure"], [{"name": "beta", "from": "1.0.0", "to": "1.1.0"}])
        self.assertIn("held uv:alpha: uv resolves nothing newer", plan.report(built))

    def test_a_named_package_is_refused_when_its_compile_would_move_the_tool(self):
        with self.assertRaisesRegex(
            plan.PlanError, "alpha==0.9.0, not alpha==1.0.0; the tool is held: uv resolves nothing"
        ):
            self.plan_named(["0.9.0", "0.9.0"], beta="1.1.0", age=1)

    def test_only_the_named_package_may_move_in_the_second_compile(self):
        frozen = "beta==1.0.0\nalpha==1.0.0\ndelta==1.0.0\n"
        self.replies[("uv", "pip", "freeze")] = (0, frozen, "")
        self.plan_named(["1.0.0", "1.0.0"], beta="1.1.0", moves_with=["delta"])
        moving = [
            [cmd[i + 1] for i, word in enumerate(cmd) if word == "-P"] for cmd in self.commands[-2:]
        ]
        self.assertEqual(moving, [["alpha", "delta", "beta"], ["beta"]])
        self.assertEqual(self.starts[1], self.starts[0])

    def test_a_named_tool_with_nothing_newer_says_so_under_any_spelling(self):
        def held(target, latest):
            listed = f"alpha v1.0.0 [latest: {latest}]\n" if latest else ""
            self.replies[("uv", "tool", "list", "--outdated")] = (0, listed, "")
            env = env_for(
                self.root, {"uv": [{"name": "alpha"}]}, replies=self.replies, writes=self.writes
            )
            targets = [target] if target else []
            return plan.build(env, {"kind": "upgrade", "targets": targets, "packages": []})["held"]

        reason = plan.NOTHING_LISTED + plan.MAY_HIDE["uv"]
        self.assertEqual(held("uv:Alpha", None), {"uv:Alpha": reason})
        self.assertEqual(held("uv:Alpha", "2.0.0"), {})
        self.assertEqual(held(None, None), {})

    def test_a_held_tool_names_its_reason(self):
        reason = "uv resolves nothing newer under the release age and its other requirements"
        for age, version in ((1, "0.9.0"), (48, "1.0.0")):
            with self.subTest(version=version):
                env = env_for(
                    self.root,
                    {"uv": [{"name": "alpha"}]},
                    replies=self.replies,
                    writes=self.compile_pins(version),
                    fetch=self.fetch_age(age),
                )
                built = plan.build(env, {"kind": "upgrade", "targets": [], "packages": []})
                self.assertEqual(built["actions"], [])
                self.assertEqual(built["held"], {"uv:alpha": reason})
                self.assertIn(f"held uv:alpha: {reason}", plan.report(built))
                self.assertEqual(built["digest"], plan.digest(applying._parts(built)))
                self.assertEqual(built["observations"], {})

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
