"""The Brewfiles `toolchain export` prints."""

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from support import load

from toolchain_management import brewfile
from toolchain_management.requirements import file_url

SMALL = {
    "taps": [
        {"name": "antoniorodr/memo"},
        {"name": "can1357/tap", "url": "https://github.com/can1357/homebrew-tap.git"},
        {
            "name": "hengyangds/tap",
            "url": "https://github.com/HengYangDS/homebrew-tap.git",
            "trusted": True,
        },
    ],
    "formulae": [
        {"name": "act", "desc": "Run your GitHub Actions locally"},
        {"name": "atuin", "desc": "Improved shell history", "restart_service": "changed"},
        {"name": "ffmpeg", "desc": "Play audio and video", "pin": True, "hold": "kept at 9.1"},
        {
            "name": "imagemagick-full",
            "desc": "Tools for images",
            "note": "(imagemagick and imagemagick-full conflict)",
            "link": True,
        },
        {"name": "steipete/tap/remindctl", "desc": "Fast CLI for Apple Reminders", "trusted": True},
        {"name": "a#b"},
    ],
    "casks": [
        {"name": "typora", "desc": "Document editor", "args": {"language": "en"}},
        {"name": "hengyangds/tap/aigw", "desc": "Local control plane", "trusted": True},
    ],
    "mas": [{"name": "文心", "id": 6760705915}],
    "go": [{"name": "github.com/Hyaxia/blogwatcher/cmd/blogwatcher"}],
    "npm": [
        {"name": "@jackwener/opencli"},
        {"name": "mcporter", "desc": "MCP runtime", "note": "moved from tap"},
    ],
    "uv": [
        {"name": "agent-reach", "with": ["feedparser-sgmllib==2.1.0", "feedparser==6.0.14"]},
        {"name": "glmocr", "extras": ["layout"]},
        {"name": "arize-phoenix", "spec": "==23.0.0"},
    ],
}


class Brewfile(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def test_brewfile_lines(self):
        text = brewfile.brewfile(load(self.root / "catalog", SMALL))
        expected = [
            brewfile.HEADER,
            'tap "can1357/tap", "https://github.com/can1357/homebrew-tap.git"',
            'tap "hengyangds/tap", "https://github.com/HengYangDS/homebrew-tap.git", trusted: true',
            '# Run your GitHub Actions locally\nbrew "act"',
            'brew "atuin", restart_service: :changed',
            'brew "ffmpeg", pin: true',
            "# Tools for images\n# (imagemagick and imagemagick-full conflict)\n"
            'brew "imagemagick-full", link: true',
            'brew "steipete/tap/remindctl", trusted: true',
            'brew "a\\#b"',
            'cask "typora", args: { language: "en" }',
            'cask "hengyangds/tap/aigw", trusted: true',
            'mas "文心", id: 6760705915',
            brewfile.UV_NOTE,
            'go "github.com/Hyaxia/blogwatcher/cmd/blogwatcher"',
            '# MCP runtime\n# moved from tap\nnpm "mcporter"',
        ]
        for line in expected:
            self.assertIn(line + "\n", text)
        self.assertNotIn("kept at 9.1", text)

    def test_uv_lines_use_absolute_file_urls(self):
        vendor = self.root / "catalog dir" / "vendor"
        vendor.mkdir(parents=True)
        for name in ("a.whl", "b.whl"):
            (vendor / name).touch()
        tools = {
            "uv": [
                {
                    "name": "reach",
                    "path": "vendor/a.whl",
                    "with": ["dep @ file://vendor/b.whl"],
                }
            ]
            + SMALL["uv"]
        }
        text = brewfile.brewfile_uv(load(self.root / "catalog dir", tools))
        self.assertEqual(text.splitlines()[: len(brewfile.UV_HEADER)], brewfile.UV_HEADER)
        a, b = file_url(vendor / "a.whl"), file_url(vendor / "b.whl")
        self.assertIn(f'uv "reach @ {a}", with: ["dep @ {b}"]\n', text)
        self.assertIn(
            'uv "agent-reach", with: ["feedparser-sgmllib==2.1.0", "feedparser==6.0.14"]\n', text
        )
        self.assertIn('uv "glmocr[layout]"\n', text)
        self.assertIn('uv "arize-phoenix==23.0.0"\n', text)
        self.assertIn("%20", a)

    def test_home_paths_resolve_from_the_home_directory(self):
        with tempfile.TemporaryDirectory() as home, mock.patch.dict("os.environ", {"HOME": home}):
            (Path(home) / "projects" / "symphron").mkdir(parents=True)
            text = brewfile.brewfile_uv(
                load(
                    self.root / "catalog",
                    {"uv": [{"name": "symphron", "path": "~/projects/symphron"}]},
                )
            )
            url = file_url(Path(home) / "projects" / "symphron")
        self.assertIn(f'uv "symphron @ {url}"\n', text)

    def test_quote_escapes_ruby_interpolation(self):
        self.assertEqual(brewfile.quote("a#{b}"), '"a\\#{b}"')
        self.assertEqual(brewfile.quote('say "x"'), '"say \\"x\\""')

    @unittest.skipUnless(shutil.which("ruby"), "ruby is not installed")
    def test_the_uv_file_evaluates_in_ruby_to_the_same_requirements(self):
        vendor = self.root / "checkout #1" / "vendor"
        vendor.mkdir(parents=True)
        (vendor / "a.whl").touch()
        tools = {
            "uv": [
                {"name": "tool", "path": "vendor/a.whl", "with": ["dep @ file://vendor/a.whl"]},
                {"name": "pinned", "spec": "==1.2.3"},
            ]
        }
        path = self.root / "Brewfile.uv"
        path.write_text(
            brewfile.brewfile_uv(load(self.root / "checkout #1", tools)), encoding="utf-8"
        )
        script = (
            "require 'json'; dsl = Object.new; "
            "def dsl.uv(name, options = {}); (@entries ||= []) << [name, options]; end; "
            "dsl.instance_eval(File.read(ARGV[0]), ARGV[0]); "
            "puts JSON.generate(dsl.instance_variable_get(:@entries))"
        )
        done = subprocess.run(
            ["ruby", "-e", script, str(path)],
            check=True,
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            timeout=60,
        )
        wheel = file_url(vendor / "a.whl")
        self.assertEqual(
            json.loads(done.stdout),
            [["tool @ " + wheel, {"with": ["dep @ " + wheel]}], ["pinned==1.2.3", {}]],
        )


if __name__ == "__main__":
    unittest.main()
