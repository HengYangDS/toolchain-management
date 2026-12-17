"""Tests for tools-manifest.py. Run with any Python 3.11 or later:
  python3 -I -m unittest discover -s <this folder> -p 'test_tools_manifest.py'
(-I keeps the user site out; the test loads the script by path itself.)

Readers get a fake command runner and temporary directories, so nothing here
touches the network or the host's package managers.
"""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location("tools_manifest", os.path.join(HERE, "tools-manifest.py"))
tools = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tools)

SMALL = {
    "taps": [
        {"name": "antoniorodr/memo"},
        {"name": "can1357/tap", "url": "https://github.com/can1357/homebrew-tap.git"},
        {"name": "hengyangds/tap", "url": "https://github.com/HengYangDS/homebrew-tap.git", "trusted": True},
    ],
    "formulae": [
        {"name": "act", "desc": "Run your GitHub Actions locally"},
        {"name": "atuin", "desc": "Improved shell history", "restart_service": "changed"},
        {"name": "ffmpeg", "desc": "Play audio and video", "pin": True},
        {"name": "imagemagick-full", "desc": "Tools for images", "note": "(imagemagick and imagemagick-full conflict)",
         "link": True},
        {"name": "steipete/tap/remindctl", "desc": "Fast CLI for Apple Reminders", "trusted": True},
    ],
    "casks": [
        {"name": "typora", "desc": "Document editor", "args": {"language": "en"}},
        {"name": "hengyangds/tap/aigw", "desc": "Local control plane", "trusted": True},
    ],
    "mas": [{"name": "文心", "id": 6760705915}],
    "go": [{"name": "github.com/Hyaxia/blogwatcher/cmd/blogwatcher"}],
    "npm": [{"name": "@jackwener/opencli"}, {"name": "mcporter", "desc": "MCP runtime", "note": "moved from tap"}],
    "uv": [
        {"name": "agent-reach", "with": ["feedparser-sgmllib==2.1.0", "feedparser==6.0.14"]},
        {"name": "glmocr", "extras": ["layout"]},
        {"name": "hindsight-embed", "with": ["hindsight-api==1.3.2"]},
    ],
    "pnpm": [{"name": "paperclipai"}],
    "mise": [{"name": "github:HengYangDS/architecture-publisher", "version": "latest"},
             {"name": "npm", "version": "12.2.3"}],
}


def runner(replies):
    """A fake run(): the reply whose key is a prefix of the command."""
    def run(cmd, timeout, env=None):
        for prefix, reply in replies.items():
            if tuple(cmd[:len(prefix)]) == prefix:
                return reply
        raise AssertionError(f"unexpected command {cmd}")
    return run


def toml_value(value):
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ", ".join(toml_value(v) for v in value) + "]"
    if isinstance(value, dict):
        return "{ " + ", ".join(f"{k} = {toml_value(v)}" for k, v in value.items()) + " }"
    return str(value)


def receipt(tool_dir, name, requirements):
    os.makedirs(os.path.join(tool_dir, name), exist_ok=True)
    with open(os.path.join(tool_dir, name, "uv-receipt.toml"), "w", encoding="utf-8") as handle:
        handle.write("[tool]\nrequirements = " + toml_value(requirements) + "\n")


class Pieces(unittest.TestCase):
    def test_validation_rejects_unknown_channel_duplicates_and_bad_values(self):
        with self.assertRaisesRegex(ValueError, "unknown"):
            tools.validate({"formula": []})
        with self.assertRaisesRegex(ValueError, "duplicate"):
            tools.validate({"taps": [{"name": "a/b"}, {"name": "a/b"}]})
        with self.assertRaisesRegex(ValueError, "extras"):
            tools.validate({"uv": [{"name": "glmocr[layout]"}]})
        with self.assertRaisesRegex(ValueError, "id"):
            tools.validate({"mas": [{"name": "x", "id": "1"}]})
        with self.assertRaisesRegex(ValueError, "version is required"):
            tools.validate({"mise": [{"name": "npm"}]})
        with self.assertRaisesRegex(ValueError, "restart_service"):
            tools.validate({"formulae": [{"name": "x", "restart_service": "always"}]})
        with self.assertRaisesRegex(ValueError, "note"):
            tools.validate({"npm": [{"name": "x", "note": "two\nlines"}]})
        with self.assertRaisesRegex(ValueError, "PEP 503"):
            tools.validate({"uv": [{"name": "Serena_Agent"}]})
        with self.assertRaisesRegex(ValueError, "spec or path"):
            tools.validate({"uv": [{"name": "x", "spec": "==1.0", "path": "/w/x.whl"}]})
        with self.assertRaisesRegex(ValueError, "version pin"):
            tools.validate({"uv": [{"name": "x", "spec": "1.0"}]})
        with self.assertRaisesRegex(ValueError, "version pin"):
            tools.validate({"uv": [{"name": "x", "spec": ">=1.0<2.0"}]})
        with self.assertRaisesRegex(ValueError, "version pin"):
            tools.validate({"uv": [{"name": "x", "spec": ">=not-a-version"}]})
        with self.assertRaisesRegex(ValueError, "version pin"):
            tools.validate({"uv": [{"name": "x", "spec": "=="}]})
        with self.assertRaisesRegex(ValueError, "project name"):
            tools.validate({"uv": [{"name": "ruff==1"}]})
        with self.assertRaisesRegex(ValueError, "path must not be empty"):
            tools.validate({"uv": [{"name": "x", "path": ""}]})
        with self.assertRaisesRegex(ValueError, "empty file://"):
            tools.validate({"uv": [{"name": "x", "with": ["dep @ file://"]}]})
        with self.assertRaisesRegex(ValueError, "missing file"):
            tools.validate({"uv": [{"name": "x", "path": "vendor/missing.whl"}]})
        with self.assertRaisesRegex(ValueError, "Ruby identifiers"):
            tools.validate({"casks": [{"name": "x", "args": {"bad key": "v"}}]})
        valid = tools.validate({"uv": [{"name": "x", "spec": "==1.0.0rc1"},
                                       {"name": "y", "spec": "==2.0.0+local"}]})
        self.assertEqual([e["spec"] for e in valid["uv"]], ["==1.0.0rc1", "==2.0.0+local"])

    def test_validation_fills_missing_channels(self):
        manifest = tools.validate({"taps": [{"name": "a/b"}]})
        self.assertEqual(manifest["taps"], [{"name": "a/b"}])
        self.assertEqual(manifest["uv"], [])

    def test_brewfile_lines(self):
        brew = tools.render_brewfile(SMALL)
        self.assertIn('tap "can1357/tap", "https://github.com/can1357/homebrew-tap.git"\n', brew)
        self.assertIn('tap "hengyangds/tap", "https://github.com/HengYangDS/homebrew-tap.git", trusted: true\n', brew)
        self.assertIn('# Run your GitHub Actions locally\nbrew "act"\n', brew)
        self.assertIn('brew "atuin", restart_service: :changed\n', brew)
        self.assertIn('brew "ffmpeg", pin: true\n', brew)
        self.assertIn('# Tools for images\n# (imagemagick and imagemagick-full conflict)\nbrew "imagemagick-full", link: true\n',
                      brew)
        self.assertIn('brew "steipete/tap/remindctl", trusted: true\n', brew)
        self.assertIn('cask "typora", args: { language: "en" }\n', brew)
        self.assertIn('cask "hengyangds/tap/aigw", trusted: true\n', brew)
        self.assertIn('mas "文心", id: 6760705915\n', brew)
        self.assertIn('go "github.com/Hyaxia/blogwatcher/cmd/blogwatcher"\n', brew)
        self.assertIn('# MCP runtime\n# moved from tap\nnpm "mcporter"\n', brew)

    def test_uv_lines(self):
        uv = tools.render_brewfile_uv(SMALL)
        self.assertIn('uv "agent-reach", with: ["feedparser-sgmllib==2.1.0", "feedparser==6.0.14"]\n', uv)
        self.assertIn('uv "glmocr[layout]"\n', uv)
        self.assertIn('uv "hindsight-embed", with: ["hindsight-api==1.3.2"]\n', uv)
        with tempfile.TemporaryDirectory() as repo:
            vendor = os.path.join(repo, "vendor")
            os.makedirs(vendor)
            for name in ("a.whl", "b.whl"):
                open(os.path.join(vendor, name), "w", encoding="utf-8").close()
            manifest = tools.validate({"uv": [
                {"name": "agent-reach", "path": "vendor/a.whl", "with": ["dep @ file://vendor/b.whl"]},
                {"name": "arize-phoenix", "spec": "==23.0.0"}]}, repo=repo)
            rendered = tools.render_brewfile_uv(manifest)
        self.assertIn('uv "agent-reach @ #{uv_file_url.(File.join(__dir__, "vendor/a.whl"))}", '
                      'with: ["dep @ #{uv_file_url.(File.join(__dir__, "vendor/b.whl"))}"]\n', rendered)
        self.assertIn('uv "arize-phoenix==23.0.0"\n', rendered)

    def test_uv_output_does_not_depend_on_the_checkout_path(self):
        for label in ("one", "checkout #2 with space"):
            with tempfile.TemporaryDirectory() as parent:
                repo = os.path.join(parent, label)
                os.makedirs(os.path.join(repo, "vendor"))
                os.makedirs(os.path.join(repo, "vendor dir"))
                for name in ("vendor/a.whl", "vendor dir/a.whl"):
                    open(os.path.join(repo, name), "w", encoding="utf-8").close()
                manifest = tools.validate({"uv": [{"name": "tool", "path": "vendor dir/a.whl"}]}, repo=repo)
                rendered = tools.render_brewfile_uv(manifest)
            self.assertIn('uv "tool @ #{uv_file_url.(File.join(__dir__, "vendor dir/a.whl"))}"\n', rendered)

    def test_relative_paths_escape_ruby_interpolation(self):
        entry = {"name": "tool", "path": "vendor/a#{b}.whl",
                 "with": ["dep @ file://vendor/c#{d}.whl"]}
        rendered = tools.render_uv(entry)
        self.assertIn('File.join(__dir__, "vendor/a\\#{b}.whl")', rendered)
        self.assertIn('File.join(__dir__, "vendor/c\\#{d}.whl")', rendered)

    def test_uv_home_paths_resolve_from_dir_home(self):
        with tempfile.TemporaryDirectory() as home:
            os.makedirs(os.path.join(home, "projects", "symphron"))
            old_home = os.environ.get("HOME")
            os.environ["HOME"] = home
            try:
                manifest = tools.validate({"uv": [{"name": "symphron", "path": "~/projects/symphron"}]},
                                          repo=os.path.join(home, "elsewhere"))
            finally:
                if old_home is None:
                    os.environ.pop("HOME", None)
                else:
                    os.environ["HOME"] = old_home
        rendered = tools.render_brewfile_uv(manifest)
        self.assertIn('uv "symphron @ #{uv_file_url.(File.join(Dir.home, "projects/symphron"))}"\n', rendered)

    def test_validation_checks_absolute_and_home_refs_exist(self):
        with self.assertRaisesRegex(ValueError, "missing file /no/such/a.whl"):
            tools.validate({"uv": [{"name": "x", "path": "/no/such/a.whl"}]})
        with self.assertRaisesRegex(ValueError, "missing file"):
            tools.validate({"uv": [{"name": "x", "with": ["dep @ file:///no/such/b.whl"]}]})
        with self.assertRaisesRegex(ValueError, "missing file"):
            tools.validate({"uv": [{"name": "x", "path": "~/no-such-toolchain-dir/a.whl"}]})

    @unittest.skipUnless(shutil.which("ruby"), "ruby is not installed")
    def test_generated_uv_file_evaluates_from_any_checkout(self):
        with tempfile.TemporaryDirectory() as parent:
            repo = os.path.join(parent, "checkout #1")
            home = os.path.join(parent, "home")
            os.makedirs(os.path.join(repo, "vendor"))
            os.makedirs(os.path.join(repo, "vendor dir"))
            os.makedirs(os.path.join(home, "w"))
            for path in (os.path.join(repo, "vendor", "a.whl"), os.path.join(repo, "vendor dir", "c.whl"),
                         os.path.join(home, "w", "b.whl")):
                open(path, "w", encoding="utf-8").close()
            old_home = os.environ.get("HOME")
            os.environ["HOME"] = home
            try:
                manifest = tools.validate({"uv": [
                    {"name": "tool", "path": "vendor/a.whl", "with": ["dep @ file://vendor/a.whl"]},
                    {"name": "spaced", "path": "vendor dir/c.whl"},
                    {"name": "home-tool", "path": "~/w/b.whl"},
                    {"name": "pinned", "spec": "==1.2.3"}]}, repo=repo)
            finally:
                if old_home is None:
                    os.environ.pop("HOME", None)
                else:
                    os.environ["HOME"] = old_home
            brewfile = os.path.join(repo, "Brewfile.uv")
            with open(brewfile, "w", encoding="utf-8") as handle:
                handle.write(tools.render_brewfile_uv(manifest))
            script = ("require 'json'; dsl = Object.new; "
                      "def dsl.uv(name, options = {}); (@entries ||= []) << [name, options]; end; "
                      "dsl.instance_eval(File.read(ARGV[0]), ARGV[0]); "
                      "puts JSON.generate(dsl.instance_variable_get(:@entries))")
            done = subprocess.run(["ruby", "-e", script, brewfile], check=True, capture_output=True,
                                  text=True, env={**os.environ, "HOME": home})
            entries = json.loads(done.stdout)
        wheel = tools.file_url(os.path.join(repo, "vendor", "a.whl"))
        self.assertEqual(entries[0], ["tool @ " + wheel, {"with": ["dep @ " + wheel]}])
        self.assertEqual(entries[1], ["spaced @ " + tools.file_url(os.path.join(repo, "vendor dir", "c.whl")), {}])
        self.assertEqual(entries[2], ["home-tool @ " + tools.file_url(os.path.join(home, "w", "b.whl")), {}])
        self.assertEqual(entries[3], ["pinned==1.2.3", {}])

    def test_normalize_requirement_sorts_extras_and_normalizes_name(self):
        self.assertEqual(tools.normalize_requirement("dep[b,a]==1.0"), "dep[a,b]==1.0")
        self.assertEqual(tools.normalize_requirement("Foo_Bar @ file:///w/a.whl"), "foo-bar @ file:///w/a.whl")
        self.assertEqual(tools.normalize_requirement("dep[b, a] == 1.0"), "dep[a,b]==1.0")
        self.assertEqual(tools.requirement_text({"name": "tool", "path": "/a b/c#d.whl"}),
                         "tool @ file:///a%20b/c%23d.whl")

    def test_quote_escapes_ruby_interpolation(self):
        self.assertEqual(tools.quote("a#b"), '"a\\#b"')
        self.assertIn('brew "a\\#b"\n', tools.render_brewfile({"formulae": [{"name": "a#b"}]}))

    def test_check_generated_reports_changed_and_missing_files(self):
        with tempfile.TemporaryDirectory() as repo:
            manifest = tools.validate(SMALL)
            tools.write_generated(manifest, repo=repo)
            self.assertEqual(sorted(os.listdir(repo)), ["Brewfile", "Brewfile.uv"])
            self.assertEqual(tools.check_generated(manifest, repo=repo), {})
            changed = tools.validate({**SMALL, "formulae": SMALL["formulae"] + [{"name": "new-tool"}]})
            self.assertEqual(tools.check_generated(changed, repo=repo), {os.path.join(repo, "Brewfile"): "differs"})
            os.remove(os.path.join(repo, "Brewfile.uv"))
            self.assertEqual(tools.check_generated(manifest, repo=repo), {os.path.join(repo, "Brewfile.uv"): "missing"})

    def test_repository_files_are_generated_from_manifest(self):
        manifest = tools.load_manifest()
        with open(os.path.join(tools.REPO, "Brewfile"), encoding="utf-8") as handle:
            brew = handle.read()
        with open(os.path.join(tools.REPO, "Brewfile.uv"), encoding="utf-8") as handle:
            uv = handle.read()
        self.assertEqual(brew, tools.render_brewfile(manifest))
        self.assertEqual(uv, tools.render_brewfile_uv(manifest))
        self.assertEqual(tools.check_generated(manifest), {})

    def test_main_generate_check_and_bad_manifest_exit_codes(self):
        with tempfile.TemporaryDirectory() as repo:
            manifest_path = os.path.join(repo, "tools.toml")
            old_manifest, old_repo = tools.MANIFEST_PATH, tools.REPO
            tools.MANIFEST_PATH, tools.REPO = manifest_path, repo
            try:
                with open(manifest_path, "w", encoding="utf-8") as handle:
                    handle.write('formulae = [{ name = "act" }]\n')
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(tools.main(["generate", "--check"]), 1)
                    self.assertEqual(tools.main(["generate"]), 0)
                    self.assertEqual(tools.main(["generate", "--check"]), 0)
                self.assertIn("Brewfile", out.getvalue())
                os.remove(os.path.join(repo, "Brewfile.uv"))
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(tools.main(["generate", "--check"]), 1)
                self.assertIn("missing", out.getvalue())
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(tools.main(["generate"]), 0)
                os.remove(os.path.join(repo, "Brewfile.uv"))
                os.mkdir(os.path.join(repo, "Brewfile.uv"))
                with contextlib.redirect_stderr(io.StringIO()) as err:
                    self.assertEqual(tools.main(["generate", "--check"]), 2)
                self.assertIn("cannot read a generated file", err.getvalue())
                os.rmdir(os.path.join(repo, "Brewfile.uv"))
                with open(manifest_path, "w", encoding="utf-8") as handle:
                    handle.write("unknown = []\n")
                with contextlib.redirect_stderr(io.StringIO()) as err:
                    self.assertEqual(tools.main(["generate", "--check"]), 2)
                    self.assertEqual(tools.main(["reconcile"]), 2)
                self.assertIn("cannot read tools.toml", err.getvalue())
                os.remove(manifest_path)
                with contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(tools.main(["generate"]), 2)
            finally:
                tools.MANIFEST_PATH, tools.REPO = old_manifest, old_repo


class Reconcile(unittest.TestCase):
    def test_taps_missing_and_undeclared(self):
        r = tools.check_taps([{"name": "a/b"}, {"name": "e/f"}], run=runner({("brew", "tap"): (0, "a/b\nc/d\n", "")}))
        self.assertEqual(r["missing"], ["e/f"])
        self.assertEqual(r["undeclared"], ["c/d"])
        self.assertEqual((r["declared"], r["installed"]), (2, 2))

    def test_formulae_use_installed_on_request_including_non_leaves(self):
        records = [
            ("act", "act", True), ("deno", "deno", True),
            ("memo", "antoniorodr/memo/memo", True), ("rust", "rust", True),
            ("openjdk@25", "openjdk@25", True), ("openssl@3", "openssl@3", False),
        ]
        info = {"formulae": [{"name": name, "full_name": full_name,
                              "installed": [{"installed_on_request": on_request}]}
                             for name, full_name, on_request in records]}
        entries = [{"name": "act"}, {"name": "deno"}, {"name": "antoniorodr/memo/memo"}]
        run = runner({("brew", "info", "--json=v2", "--installed"): (0, json.dumps(info), "")})
        r = tools.check_formulae(entries, run=run)
        self.assertEqual(r["missing"], [])
        self.assertEqual(r["undeclared"], ["openjdk@25", "rust"])
        self.assertEqual((r["declared"], r["installed"], r["requested"]), (3, 6, 5))

    def test_casks_compare_short_names(self):
        r = tools.check_casks([{"name": "hengyangds/tap/aigw"}],
                              run=runner({("brew", "list", "--cask"): (0, "aigw\nopen-design\n", "")}))
        self.assertEqual(r["missing"], [])
        self.assertEqual(r["undeclared"], ["open-design"])

    def test_mas_compares_ids(self):
        out = "6760705915  文心                       (3.3.7)\n1354318707  Core Tunnel                (5.2.2)\n"
        entries = [{"name": "文心", "id": 6760705915}, {"name": "Xcode", "id": 497799835}]
        r = tools.check_mas(entries, run=runner({("mas", "list"): (0, out, "")}))
        self.assertEqual(r["missing"], ["Xcode (497799835)"])
        self.assertEqual(r["undeclared"], ["Core Tunnel (1354318707)"])

    def test_go_reads_gobin(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("blogwatcher", "other"):
                open(os.path.join(folder, name), "w", encoding="utf-8").close()
            entries = [{"name": "github.com/Hyaxia/blogwatcher/cmd/blogwatcher"},
                       {"name": "example.com/x/cmd/missing"}]
            r = tools.check_go(entries, run=runner({("go", "env"): (0, folder + "\n/tmp/gopath\n", "")}))
        self.assertEqual(r["missing"], ["missing"])
        self.assertEqual(r["undeclared"], ["other"])

    def test_go_uses_first_gopath_when_gobin_is_empty(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            os.makedirs(os.path.join(first, "bin"))
            open(os.path.join(first, "bin", "tool"), "w", encoding="utf-8").close()
            r = tools.check_go([{"name": "example.com/tool"}], run=runner(
                {("go", "env"): (0, "\n" + first + os.pathsep + second + "\n", "")}))
        self.assertEqual(r["missing"], [])
        self.assertEqual(r["undeclared"], [])

    def test_npm_leaves_out_npm_itself(self):
        deps = {"dependencies": {"mcporter": {"version": "0.18.0"}, "npm": {"version": "11.21.3"},
                                 "extra": {"version": "1.0"}}}
        run = runner({("mise", "which"): (0, "/x/npm\n", ""), ("/x/npm", "ls"): (0, json.dumps(deps), "")})
        r = tools.check_npm([{"name": "mcporter"}], run=run)
        self.assertEqual(r["missing"], [])
        self.assertEqual(r["undeclared"], ["extra"])
        self.assertEqual(r["installed"], 2)

    def test_npm_accepts_exit_one_with_a_package_list(self):
        deps = {"dependencies": {"mcporter": {"version": "0.18.0"}}}
        run = runner({("mise", "which"): (0, "/x/npm\n", ""),
                      ("/x/npm", "ls"): (1, json.dumps(deps), "npm error extraneous")})
        r = tools.check_npm([{"name": "mcporter"}], run=run)
        self.assertEqual(r["missing"], [])

    def test_npm_fails_when_exit_one_has_no_package_list(self):
        run = runner({("mise", "which"): (0, "/x/npm\n", ""), ("/x/npm", "ls"): (1, "", "npm error network")})
        with self.assertRaisesRegex(RuntimeError, "network"):
            tools.check_npm([{"name": "mcporter"}], run=run)

    def test_npm_ignores_missing_placeholders(self):
        deps = {"dependencies": {"mcporter": {"version": "0.18.0"}, "gone": {"missing": True}}}
        run = runner({("mise", "which"): (0, "/x/npm\n", ""),
                      ("/x/npm", "ls"): (1, json.dumps(deps), "")})
        r = tools.check_npm([{"name": "mcporter"}, {"name": "gone"}], run=run)
        self.assertEqual(r["missing"], ["gone"])
        self.assertEqual(r["undeclared"], [])
        self.assertEqual(r["installed"], 1)

    def test_uv_compares_main_requirement_extras_and_with_against_receipts(self):
        with tempfile.TemporaryDirectory() as tool_dir:
            receipt(tool_dir, "agent-reach", [{"name": "agent-reach", "path": "/w/a.whl"},
                                              {"name": "feedparser", "path": "/w/b.whl"},
                                              {"name": "feedparser-sgmllib", "path": "/w/c.whl"}])
            receipt(tool_dir, "glmocr", [{"name": "glmocr", "extras": ["layout"]}])
            receipt(tool_dir, "hindsight-embed", [{"name": "hindsight-embed", "specifier": "==1.3.2"},
                                                  {"name": "hindsight-api", "specifier": "==1.3.2"}])
            receipt(tool_dir, "arize-phoenix", [{"name": "arize-phoenix", "specifier": "==23.0.0"}])
            receipt(tool_dir, "drift", [{"name": "drift", "extras": ["mcp"]}, {"name": "dep", "specifier": "==1.0"}])
            receipt(tool_dir, "wheel-tool", [{"name": "wheel-tool", "path": "/old/a.whl"}])
            receipt(tool_dir, "foo_bar", [{"name": "foo_bar"}])
            listing = ("agent-reach v1.6.1 [required: file:///w/a.whl]\n- agent-reach\nglmocr v0.1.5\n- glmocr\n"
                       "hindsight-embed v1.3.2 [required: ==1.3.2]\n- hindsight-embed\n"
                       "arize-phoenix v23.0.0 [required: ==23.0.0]\n- arize-phoenix\n"
                       "drift v2.0.0\n- drift\nwheel-tool v1.0 [required: file:///old/a.whl]\n- wheel-tool\n"
                       "foo_bar v1.0\n- foo_bar\nextra-tool v1.0\n- extra-tool\n")
            run = runner({("uv", "tool", "list"): (0, listing, ""), ("uv", "tool", "dir"): (0, tool_dir + "\n", "")})
            entries = [{"name": "agent-reach", "path": "/w/a.whl",
                        "with": ["feedparser-sgmllib @ file:///w/c.whl", "feedparser @ file:///w/b.whl"]},
                       {"name": "glmocr", "extras": ["layout"]},
                       {"name": "hindsight-embed", "spec": "==1.3.2", "with": ["hindsight-api==1.3.2"]},
                       {"name": "arize-phoenix", "spec": "==23.0.0"},
                       {"name": "drift", "extras": ["serve"], "spec": "==2.0", "with": ["dep==2.0"]},
                       {"name": "wheel-tool", "path": "/new/a.whl"},
                       {"name": "foo-bar"},
                       {"name": "absent"}]
            r = tools.check_uv(entries, run=run)
        self.assertEqual(r["missing"], ["absent"])
        self.assertEqual(r["undeclared"], ["extra-tool"])
        self.assertEqual(r["mismatch"], [
            {"name": "drift", "declared": 'requirement drift[serve]==2.0; with ["dep==2.0"]',
             "installed": 'requirement drift[mcp]; with ["dep==1.0"]'},
            {"name": "wheel-tool", "declared": "requirement wheel-tool @ file:///new/a.whl",
             "installed": "requirement wheel-tool @ file:///old/a.whl"}])

    def test_uv_compares_a_home_directory_receipt(self):
        with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as tool_dir:
            source = os.path.join(home, "projects", "symphron")
            os.makedirs(source)
            receipt(tool_dir, "symphron", [{"name": "symphron", "directory": source}])
            listing = "symphron v1.0.0 [required: directory]\n- symphron\n"
            run = runner({("uv", "tool", "list"): (0, listing, ""), ("uv", "tool", "dir"): (0, tool_dir + "\n", "")})
            old_home = os.environ.get("HOME")
            os.environ["HOME"] = home
            try:
                r = tools.check_uv([{"name": "symphron", "path": "~/projects/symphron"}], run=run)
            finally:
                if old_home is None:
                    os.environ.pop("HOME", None)
                else:
                    os.environ["HOME"] = old_home
        self.assertEqual(r["mismatch"], [])
        self.assertEqual(r["missing"], [])

    def test_uv_reports_a_spec_only_mismatch(self):
        with tempfile.TemporaryDirectory() as tool_dir:
            receipt(tool_dir, "inspect-ai", [{"name": "inspect-ai", "specifier": "==0.3.297"}])
            listing = "inspect-ai v0.3.297 [required: ==0.3.297]\n- inspect-ai\n"
            run = runner({("uv", "tool", "list"): (0, listing, ""), ("uv", "tool", "dir"): (0, tool_dir + "\n", "")})
            r = tools.check_uv([{"name": "inspect-ai", "spec": "==0.3.298"}], run=run)
        self.assertEqual(r["mismatch"], [{"name": "inspect-ai", "declared": "requirement inspect-ai==0.3.298",
                                          "installed": "requirement inspect-ai==0.3.297"}])

    def test_pnpm_reads_dependencies(self):
        data = [{"path": "/x", "dependencies": {"paperclipai": {"version": "2026.1214.0"},
                                                "other": {"version": "1"}}}]
        r = tools.check_pnpm([{"name": "paperclipai"}], run=runner({("pnpm", "ls"): (0, json.dumps(data), "")}))
        self.assertEqual(r["missing"], [])
        self.assertEqual(r["undeclared"], ["other"])

    def test_mise_compares_versions_and_requests(self):
        data = {
            "github:HengYangDS/architecture-publisher": [{"version": "0.29.0", "requested_version": "latest",
                                                           "installed": True}],
            "npm": [{"version": "12.2.4", "requested_version": "12.2.4", "installed": True}],
            "tool": [{"version": "1.0", "requested_version": "latest", "installed": True}],
            "stale": [{"version": "1.0", "requested_version": "1.0", "installed": True}],
        }
        entries = [{"name": "github:HengYangDS/architecture-publisher", "version": "latest"},
                   {"name": "npm", "version": "12.2.3"}, {"name": "tool", "version": "1.0"},
                   {"name": "gone", "version": "1"}]
        r = tools.check_mise(entries, run=runner({("mise", "ls"): (0, json.dumps(data), "")}))
        self.assertEqual(r["missing"], ["gone"])
        self.assertEqual(r["undeclared"], ["stale"])
        self.assertEqual(r["mismatch"], [{"name": "npm", "declared": "12.2.3", "installed": "12.2.4"},
                                         {"name": "tool", "declared": "1.0", "installed": "requested latest"}])

    def test_a_failing_channel_is_reported_not_raised(self):
        def broken(entries):
            raise RuntimeError("brew tap exited 1")
        manifest = tools.validate({"taps": [{"name": "a/b"}]})
        result = tools.reconcile(manifest, channels=("tap", "pnpm"),
                                 readers={"tap": broken, "pnpm": lambda entries: tools.compare(["x"], ["x"])})
        self.assertEqual(result["channels"]["tap"]["error"], "brew tap exited 1")
        self.assertIsNone(result["channels"]["pnpm"]["error"])
        self.assertIn("Homebrew taps：读取失败", tools.report(result))
        self.assertTrue(tools.has_differences(result))

    def test_report_lists_three_kinds_of_difference(self):
        result = {"generated_at": "2026-12-17T08:30:00+00:00", "manifest": "tools.toml", "channels": {
            "cask": {"declared": 80, "installed": 92, "missing": ["gone"], "undeclared": ["open-design", "open-worker"],
                     "mismatch": [], "error": None},
            "formula": {"declared": 3, "installed": 6, "requested": 5, "missing": [], "undeclared": [],
                        "mismatch": [], "error": None},
            "uv": {"declared": 28, "installed": 28, "missing": [], "undeclared": [],
                   "mismatch": [{"name": "glmocr", "declared": 'requirement glmocr[serve]',
                                 "installed": 'requirement glmocr[layout]'}],
                   "error": None},
            "tap": {"declared": 11, "installed": 11, "missing": [], "undeclared": [], "mismatch": [], "error": None},
        }}
        text = tools.report(result)
        self.assertIn("Homebrew casks：声明 80，实装 92", text)
        self.assertIn("  - 声明了没装：gone", text)
        self.assertIn("  - 装了没声明：open-design、open-worker", text)
        self.assertIn("  - 声明与实装不同：glmocr（声明 requirement glmocr[serve]，实装 requirement glmocr[layout]）", text)
        self.assertIn("Homebrew formulae：一致（声明 3，实装 6（按请求安装 5））", text)
        self.assertIn("Homebrew taps：一致（声明 11，实装 11）", text)
        self.assertTrue(tools.has_differences(result))
        self.assertFalse(tools.has_differences({"generated_at": "x", "manifest": "tools.toml", "channels": {
            "tap": {"declared": 1, "installed": 1, "missing": [], "undeclared": [], "mismatch": [], "error": None}}}))


if __name__ == "__main__":
    unittest.main()
