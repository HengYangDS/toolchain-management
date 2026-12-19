"""The catalog: discovery, validation of both files and reference resolution."""

import tempfile
import unittest
from pathlib import Path

from support import POLICY, load, write_catalog

from toolchain_management import catalog
from toolchain_management.catalog import CatalogError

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
        ]
        for tools, pattern in cases:
            with self.subTest(tools=tools):
                self.refused(tools, pattern)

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
        self.assertEqual(loaded.resolve("vendor/a.whl"), self.root / "vendor" / "a.whl")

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


class Policy(unittest.TestCase):
    def refused(self, policy, pattern):
        with tempfile.TemporaryDirectory() as folder, self.assertRaisesRegex(CatalogError, pattern):
            load(Path(folder), {}, policy)

    def test_policy_refusals(self):
        cases = [
            ({**POLICY, "preflight": {}}, "unknown key"),
            ({**POLICY, "age": {"source": "env:AGE"}}, "mise:<setting>"),
            ({**POLICY, "age": {"source": "mise:x", "default": "24h"}}, "age: unknown key"),
            ({**POLICY, "execution": {"actors": [""]}}, "non-empty strings"),
            ({**POLICY, "unmanaged": [{"source": "x"}]}, "source and owner"),
            ({**POLICY, "unmanaged": [{"source": "x", "owner": "y", "since": "z"}]}, "unknown key"),
            ({"execution": {"actors": []}}, "age.source"),
        ]
        for policy, pattern in cases:
            with self.subTest(policy=policy):
                self.refused(policy, pattern)

    def test_policy_values(self):
        with tempfile.TemporaryDirectory() as folder:
            loaded = load(Path(folder), {})
        self.assertEqual(loaded.policy.age_source, "mise:minimum_release_age")
        self.assertEqual(loaded.policy.actors, ("host-supply-chain",))
        self.assertEqual(loaded.policy.unmanaged[0].owner, "the SKILLS session")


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

    def test_default_configuration_lives_under_the_home_config(self):
        self.assertEqual(
            catalog.config_path({}),
            Path.home() / ".config" / "toolchain-management" / "config.toml",
        )


class RepositoryCatalog(unittest.TestCase):
    def test_the_host_catalog_loads(self):
        loaded = catalog.load(REPOSITORY_CATALOG)
        self.assertTrue(loaded.entries("formula"))
        self.assertIn("host-supply-chain", loaded.policy.actors)
        names = [entry["name"] for entry in loaded.entries("uv")]
        self.assertIn("toolchain-management", names)


if __name__ == "__main__":
    unittest.main()
