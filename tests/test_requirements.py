"""Package names, requirements and file references."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from toolchain_management import requirements as r


class Requirements(unittest.TestCase):
    def test_normalize_requirement_sorts_extras_and_normalizes_name(self):
        self.assertEqual(r.normalize_requirement("dep[b,a]==1.0"), "dep[a,b]==1.0")
        self.assertEqual(
            r.normalize_requirement("Foo_Bar @ file:///w/a.whl"), "foo-bar @ file:///w/a.whl"
        )
        self.assertEqual(r.normalize_requirement("dep[b, a] == 1.0"), "dep[a,b]==1.0")
        self.assertEqual(r.normalize_requirement("==1"), "==1")

    def test_requirement_text_reads_receipt_fields(self):
        self.assertEqual(
            r.requirement_text({"name": "tool", "path": "/a b/c#d.whl"}),
            "tool @ file:///a%20b/c%23d.whl",
        )
        self.assertEqual(
            r.requirement_text({"name": "T_x", "extras": ["b", "a"], "specifier": "==1"}),
            "t-x[a,b]==1",
        )
        self.assertEqual(r.requirement_text({"name": "s", "directory": "/w/s"}), "s @ file:///w/s")

    def test_resolve_and_expand(self):
        base = Path("/catalog")
        self.assertEqual(r.resolve("vendor/a.whl", base), Path("/catalog/vendor/a.whl"))
        self.assertEqual(r.resolve("../x", base), Path("/x"))
        self.assertEqual(r.resolve("/abs/a.whl", base), Path("/abs/a.whl"))
        with tempfile.TemporaryDirectory() as home, mock.patch.dict("os.environ", {"HOME": home}):
            self.assertEqual(r.resolve("~/w/a.whl", base), Path(home) / "w" / "a.whl")
        self.assertEqual(
            r.expand_file_urls("d @ file://vendor/a.whl", base), "d @ file:///catalog/vendor/a.whl"
        )
        self.assertEqual(r.file_refs("d @ file://v/a.whl"), ["v/a.whl"])
        self.assertEqual(r.file_refs("d @ file:///w/a%20b.whl"), ["/w/a b.whl"])


if __name__ == "__main__":
    unittest.main()
