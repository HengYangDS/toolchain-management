"""The catalog: discovery, validation of both files and reference resolution."""

import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from support import POLICY, load, write_catalog

from toolchain_management import catalog
from toolchain_management.catalog import CatalogError
from toolchain_management.requirements import file_refs

REPOSITORY_CATALOG = Path(__file__).resolve().parents[1] / "catalog"


class Tools(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def refused(self, tools, pattern, policy=None):
        with self.assertRaisesRegex(CatalogError, pattern):
            load(self.root, tools, policy)

    def test_each_refusal_names_what_is_wrong(self):
        cases = [
            ({"formula": []}, "unknown top-level"),
            ({"taps": [{"name": "a/b"}, {"name": "a/b"}]}, "duplicate"),
            ({"uv": [{"name": "glmocr[layout]"}]}, "extras"),
            ({"mas": [{"name": "x", "id": "1"}]}, "id must be int"),
            ({"mas": [{"name": "x", "id": True}]}, "id must be int"),
            ({"mas": [{"name": "x"}]}, "id is required"),
            ({"mise": [{"name": "npm"}]}, "version is required"),
            ({"formulae": [{"name": "x", "restart_service": "always"}]}, "restart_service"),
            ({"npm": [{"name": "x", "note": "two\nlines"}]}, "one line"),
            ({"uv": [{"name": "Serena_Agent"}]}, "PEP 503"),
            ({"uv": [{"name": "x", "spec": "==1.0", "path": "/w/x.whl"}]}, "spec or path"),
            ({"uv": [{"name": "x", "spec": "1.0"}]}, "version pin"),
            ({"uv": [{"name": "x", "spec": ">=1.0<2.0"}]}, "version pin"),
            ({"uv": [{"name": "x", "spec": "=="}]}, "version pin"),
            ({"uv": [{"name": "ruff==1"}]}, "project name"),
            ({"uv": [{"name": "x", "path": ""}]}, "path must not be empty"),
            ({"uv": [{"name": "x", "with": ["dep @ file://"]}]}, "empty file://"),
            ({"uv": [{"name": "x", "with": [""]}]}, "non-empty strings"),
            (
                {"uv": [{"name": "x", "path": "vendor/missing.whl"}]},
                "missing file vendor/missing.whl",
            ),
            ({"uv": [{"name": "x", "path": "/no/such/a.whl"}]}, "missing file /no/such/a.whl"),
            ({"uv": [{"name": "x", "with": ["d @ file:///no/such/b.whl"]}]}, "missing file"),
            ({"casks": [{"name": "x", "args": {"bad key": "v"}}]}, "Ruby identifiers"),
            ({"casks": [{"name": "x", "args": {"k": 1}}]}, "strings to strings"),
            ({"taps": [{"name": "a/b", "hold": "x"}]}, r"taps a/b: unknown field\(s\): hold"),
            ({"mise": [{"name": "npm", "version": "1", "hold": "x"}]}, "unknown field"),
            ({"taps": [{"url": "u"}]}, "string name"),
            ({"taps": "a/b"}, "list of tables"),
            ({"taps": ["a/b"]}, "entries must be tables"),
            ({"casks": [{"name": "x", "apps": []}]}, "non-empty list of absolute paths"),
            ({"casks": [{"name": "x", "apps": ["/Applications/x"]}]}, r"/Applications/<name>\.app"),
            (
                {"casks": [{"name": "x", "apps": ["/Applications/A.app/Contents"]}]},
                r"/Applications/<name>\.app",
            ),
            (
                {"casks": [{"name": "x", "apps": ["~/Applications/A.app"]}]},
                r"/Applications/<name>\.app",
            ),
            (
                {"casks": [{"name": "x", "paths": ["Library/Toolbox"]}]},
                "non-empty list of absolute paths",
            ),
            ({"casks": [{"name": "x", "paths": [""]}]}, "non-empty list of absolute paths"),
            ({"formulae": [{"name": "x", "apps": ["/Applications/A.app"]}]}, "unknown field"),
            ({"npm": [{"name": "x", "paths": ["/opt/x"]}]}, "unknown field"),
            ({"pnpm": [{"name": "x", "hold": "why"}]}, "unknown field"),
            ({"pnpm": [{"name": "x", "service": "yes"}]}, "service must be dict"),
            (
                {"pnpm": [{"name": "x", "service": {"label": "l", "version_field": "v"}}]},
                "service.health",
            ),
            (
                {
                    "pnpm": [
                        {
                            "name": "x",
                            "service": {"label": "l", "health": "ftp://h", "version_field": "v"},
                        }
                    ]
                },
                "http or https",
            ),
            (
                {
                    "pnpm": [
                        {
                            "name": "x",
                            "service": {
                                "label": "l",
                                "health": "http://h",
                                "version_field": "v",
                                "x": 1,
                            },
                        }
                    ]
                },
                "service has unknown key",
            ),
            (
                {
                    "pnpm": [
                        {
                            "name": "x",
                            "service": {
                                "label": "l",
                                "health": "http://h",
                                "version_field": "v",
                                "backup": [],
                            },
                        }
                    ]
                },
                "service.backup must be a table",
            ),
            (
                {
                    "pnpm": [
                        {
                            "name": "x",
                            "service": {
                                "label": "l",
                                "health": "http://h",
                                "version_field": "v",
                                "backup": {"command": []},
                            },
                        }
                    ]
                },
                r"service\.backup\.command",
            ),
            (
                {
                    "pnpm": [
                        {
                            "name": "x",
                            "service": {
                                "label": "l",
                                "health": "http://h",
                                "version_field": "v",
                                "backup": {"command": ["a"], "file_field": ""},
                            },
                        }
                    ]
                },
                "file_field",
            ),
            (
                {
                    "pnpm": [
                        {
                            "name": "x",
                            "service": {
                                "label": "l",
                                "health": "http://h",
                                "version_field": "v",
                                "backup": {"command": ["a"], "x": "y"},
                            },
                        }
                    ]
                },
                "backup has unknown key",
            ),
        ]
        for tools, pattern in cases:
            with self.subTest(tools=tools):
                self.refused(tools, pattern)

    def test_claim_fields_are_kept(self):
        loaded = load(
            self.root,
            {
                "casks": [
                    {
                        "name": "x",
                        "apps": ["/Applications/Helper.app"],
                        "paths": ["/Applications/q"],
                    }
                ]
            },
        )
        entry = loaded.entries("cask")[0]
        self.assertEqual(entry["apps"], ["/Applications/Helper.app"])
        self.assertEqual(entry["paths"], ["/Applications/q"])

    def test_pnpm_service_is_kept(self):
        service = {
            "label": "ing.paperclip.paperclipai",
            "health": "http://127.0.0.1:3100/api/health",
            "version_field": "version",
            "backup": {
                "command": ["~/Library/pnpm/paperclipai", "db:backup", "--json"],
                "file_field": "backupFile",
            },
        }
        loaded = load(self.root, {"pnpm": [{"name": "paperclipai", "service": service}]})
        self.assertEqual(loaded.entries("pnpm")[0]["service"], service)

    def test_valid_entries_keep_their_order_and_every_channel_is_present(self):
        loaded = load(
            self.root,
            {"uv": [{"name": "x", "spec": "==1.0.0rc1"}, {"name": "y", "spec": "==2.0+l"}]},
        )
        self.assertEqual([e["spec"] for e in loaded.entries("uv")], ["==1.0.0rc1", "==2.0+l"])
        self.assertEqual(loaded.entries("tap"), ())
        self.assertEqual(set(loaded.tools), set(catalog.CHANNELS))

    def test_relative_wheels_resolve_against_the_catalog(self):
        (self.root / "vendor").mkdir(parents=True)
        (self.root / "vendor" / "a.whl").touch()
        loaded = load(
            self.root,
            {"uv": [{"name": "x", "path": "vendor/a.whl", "with": ["d @ file://vendor/a.whl"]}]},
        )
        self.assertEqual(loaded.entries("uv")[0]["path"], "vendor/a.whl")

    def test_hold_is_accepted_on_the_census_channels(self):
        holds = {key: [{"name": "x", "hold": "why"}] for key in ("formulae", "casks", "npm", "uv")}
        loaded = load(self.root, holds)
        self.assertEqual(loaded.entries("formula")[0]["hold"], "why")

    def test_unreadable_files_are_refused_by_name(self):
        write_catalog(self.root, {})
        (self.root / "tools.toml").write_text("taps = [", encoding="utf-8")
        with self.assertRaisesRegex(CatalogError, "tools.toml"):
            catalog.load(self.root)
        (self.root / "policy.toml").unlink()
        (self.root / "tools.toml").write_text("", encoding="utf-8")
        with self.assertRaisesRegex(CatalogError, "policy.toml"):
            catalog.load(self.root)
        absent = self.root / "absent"
        with self.assertRaisesRegex(CatalogError, f"^{absent}/tools.toml: "):
            catalog.load(absent)


PREFLIGHT = {
    "max_swap_used_gib": 32,
    "memory_pressure_level": 1,
    "host_admission_dir": "/tmp/admission",
    "proof_bound_tools": ["formula:uv"],
    "coordinate": ["formula:uv"],
}


class Policy(unittest.TestCase):
    def refused(self, policy, pattern):
        with tempfile.TemporaryDirectory() as folder, self.assertRaisesRegex(CatalogError, pattern):
            load(Path(folder), {}, policy)

    def test_policy_refusals(self):
        cases = [
            ({**POLICY, "preflight": {}}, "preflight is missing"),
            ({**POLICY, "preflight": {**PREFLIGHT, "extra": 1}}, "preflight: unknown key"),
            ({**POLICY, "preflight": {**PREFLIGHT, "max_swap_used_gib": 0}}, "positive number"),
            (
                {**POLICY, "preflight": {**PREFLIGHT, "proof_bound_tools": [""]}},
                "list of tool keys",
            ),
            (
                {**POLICY, "checks": [{"kind": "http", "url": "ftp://x", "when": ["uv:x"]}]},
                "http needs",
            ),
            (
                {
                    **POLICY,
                    "checks": [
                        {"kind": "http", "url": "http://x", "paths": ["p"], "when": ["uv:x"]}
                    ],
                },
                "http needs",
            ),
            ({**POLICY, "checks": [{"kind": "unchanged", "when": ["uv:x"]}]}, "unchanged needs"),
            ({**POLICY, "checks": [{"kind": "telepathy", "when": ["uv:x"]}]}, "http or unchanged"),
            (
                {**POLICY, "checks": [{"kind": "http", "url": "http://x", "when": []}]},
                "when must be",
            ),
            (
                {
                    **POLICY,
                    "checks": [{"kind": "http", "url": "http://x", "when": ["uv:x"], "extra": 1}],
                },
                "unknown key",
            ),
            ({**POLICY, "age": {"source": "mise:x", "advisories": ["nvd"]}}, "advisories"),
            ({**POLICY, "age": {"source": "env:AGE"}}, "mise:<setting>"),
            ({**POLICY, "age": {"source": "mise:x", "default": "24h"}}, "age: unknown key"),
            ({**POLICY, "execution": {"actors": [""]}}, "one-line strings"),
            ({**POLICY, "execution": {"actors": ["a\nb"]}}, "one-line strings"),
            ({**POLICY, "unmanaged": [{"source": "x"}]}, "source and owner"),
            ({**POLICY, "unmanaged": [{"source": "x", "owner": "y", "since": "z"}]}, "unknown key"),
            (
                {**POLICY, "unmanaged": [{"source": "x", "owner": "y", "paths": ["Library/t"]}]},
                "non-empty list of absolute paths",
            ),
            (
                {
                    **POLICY,
                    "unmanaged": [{"source": "x", "owner": "y", "apps": ["/Applications/a"]}],
                },
                r"/Applications/<name>\.app",
            ),
            (
                {**POLICY, "unmanaged": [{"source": "x", "owner": "y", "paths": []}]},
                "non-empty list of absolute paths",
            ),
            (
                {**POLICY, "unmanaged": [{"source": "x", "owner": "y", "paths": ["/"]}]},
                "must name a path below",
            ),
            (
                {**POLICY, "unmanaged": [{"source": "x", "owner": "y", "paths": ["~/"]}]},
                "must name a path below",
            ),
            ({"execution": {"actors": []}}, "age.source"),
        ]
        for policy, pattern in cases:
            with self.subTest(policy=policy):
                self.refused(policy, pattern)

    def test_unmanaged_claims_are_kept(self):
        policy = {
            **POLICY,
            "unmanaged": [
                {
                    "source": "Apps",
                    "owner": "the owner",
                    "apps": ["/Applications/X.app"],
                    "paths": ["~/toolbox", "/opt/tool"],
                }
            ],
        }
        with tempfile.TemporaryDirectory() as folder:
            loaded = load(Path(folder), {}, policy)
        item = loaded.policy.unmanaged[0]
        self.assertEqual(item.apps, ("/Applications/X.app",))
        self.assertEqual(item.paths, ("~/toolbox", "/opt/tool"))

    def test_policy_values(self):
        with tempfile.TemporaryDirectory() as folder:
            loaded = load(Path(folder), {})
        self.assertEqual(loaded.policy.age_source, "mise:minimum_release_age")
        self.assertEqual(loaded.policy.actors, ("host-supply-chain",))
        self.assertEqual(loaded.policy.unmanaged[0].owner, "the SKILLS session")
        self.assertEqual(loaded.policy.state_dir, "")
        self.assertIsNone(loaded.policy.preflight)
        self.assertEqual(loaded.policy.checks, ())

    def test_policy_plan_values(self):
        policy = {
            **POLICY,
            "age": {"source": "mise:minimum_release_age", "advisories": ["osv"]},
            "execution": {"actors": ["host-supply-chain"], "state_dir": "/tmp/state"},
            "preflight": PREFLIGHT,
            "checks": [
                {"kind": "http", "url": "http://127.0.0.1:9/health", "when": ["uv:a"]},
                {"kind": "unchanged", "paths": ["/tmp/a"], "when": ["cask:*"]},
            ],
        }
        with tempfile.TemporaryDirectory() as folder:
            loaded = load(Path(folder), {}, policy)
        self.assertEqual(loaded.policy.advisories, ("osv",))
        self.assertEqual(loaded.policy.state_dir, "/tmp/state")
        self.assertEqual(loaded.policy.preflight.proof_bound_tools, ("formula:uv",))
        self.assertEqual([check.kind for check in loaded.policy.checks], ["http", "unchanged"])
        self.assertEqual(loaded.policy.checks[0].url, "http://127.0.0.1:9/health")
        self.assertEqual(loaded.policy.checks[1].paths, ("/tmp/a",))


class Discovery(unittest.TestCase):
    def test_flag_then_configuration_file(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            self.assertEqual(catalog.locate(str(base / "c"), {}), base / "c")
            env = {"XDG_CONFIG_HOME": str(base / "config")}
            with self.assertRaisesRegex(CatalogError, "toolchain-management/config.toml"):
                catalog.locate(None, env)
            config = base / "config" / "toolchain-management" / "config.toml"
            config.parent.mkdir(parents=True)
            config.write_text('catalog = "../../c"\n', encoding="utf-8")
            self.assertEqual(catalog.locate(None, env), base / "c")
            config.write_text('catalog = ""\n', encoding="utf-8")
            with self.assertRaisesRegex(CatalogError, "catalog must name"):
                catalog.locate(None, env)
            config.write_text('catalog = "c"\nroot = "x"\n', encoding="utf-8")
            with self.assertRaisesRegex(CatalogError, "unknown key"):
                catalog.locate(None, env)
            config.write_text("catalog = [\n", encoding="utf-8")
            with self.assertRaisesRegex(CatalogError, f"^{config}: "):
                catalog.locate(None, env)
            config.unlink()
            config.mkdir()
            with self.assertRaisesRegex(CatalogError, f"^{config}: "):
                catalog.locate(None, env)

    def test_default_configuration_lives_under_the_home_config(self):
        default = Path.home() / ".config" / "toolchain-management" / "config.toml"
        self.assertEqual(catalog.config_path({}), default)
        self.assertEqual(catalog.config_path({"XDG_CONFIG_HOME": "relative"}), default)


class RepositoryCatalog(unittest.TestCase):
    def test_the_host_catalog_loads(self):
        """The repository's catalog, with its `~/` references made in a scratch home."""
        with (REPOSITORY_CATALOG / "tools.toml").open("rb") as handle:
            uv = tomllib.load(handle)["uv"]
        refs = [e["path"] for e in uv if "path" in e]
        refs += [r for e in uv for w in e.get("with", []) for r in file_refs(w)]
        with tempfile.TemporaryDirectory() as home, mock.patch.dict("os.environ", {"HOME": home}):
            for ref in (r for r in refs if r.startswith("~/")):
                target = Path(home) / ref[2:]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.touch() if target.suffix == ".whl" else target.mkdir(exist_ok=True)
            loaded = catalog.load(REPOSITORY_CATALOG)
        self.assertTrue(loaded.entries("formula"))
        self.assertIn("host-supply-chain", loaded.policy.actors)
        names = [entry["name"] for entry in loaded.entries("uv")]
        self.assertIn("toolchain-management", names)


if __name__ == "__main__":
    unittest.main()
