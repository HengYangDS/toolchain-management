"""Apply: digest binding, stale and refused runs, receipts, verification and checks."""

import hashlib
import json
import tempfile
import unittest
import unittest.mock
from datetime import UTC, datetime
from pathlib import Path

from support import load

from toolchain_management import apply as applying
from toolchain_management import plan

NOW = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)
OLD = "2026-12-01T00:00:00Z"
YOUNG = "2026-12-19T11:00:00Z"


class Host:
    """A fake npm host: one global `oh`, its outdated record and a switch to break the install."""

    def __init__(self, latest="2.0.0", published=OLD, fail=False, stays_old=False, touch=None):
        self.installed = {"oh": "1.0.0", "npm": "11"}
        self.latest = latest
        self.published = published
        self.fail = fail
        self.stays_old = stays_old
        self.touch = touch
        self.calls: list[list[str]] = []

    def run(self, cmd, timeout, env=None):
        cmd = list(cmd)
        self.calls.append(cmd)
        if cmd[:2] == ["sysctl", "vm.swapusage"]:
            return 0, "total = 4.00G  used = 0.10G  free = 3.90G", ""
        if cmd[:2] == ["sysctl", "kern.memorystatus_vm_pressure_level"]:
            return 0, "kern.memorystatus_vm_pressure_level: 1", ""
        if cmd[0] == "pgrep":
            return 1, "", ""
        if cmd[:2] == ["npm", "outdated"]:
            if self.installed["oh"] == self.latest:
                return 0, "{}", ""
            return (
                1,
                json.dumps(
                    {
                        "oh": {
                            "current": self.installed["oh"],
                            "wanted": self.latest,
                            "latest": self.latest,
                        }
                    }
                ),
                "",
            )
        if cmd[:2] == ["npm", "ls"]:
            return (
                0,
                json.dumps(
                    {"dependencies": {k: {"version": v} for k, v in self.installed.items()}}
                ),
                "",
            )
        if cmd[:3] == ["npm", "prefix", "-g"]:
            return 0, "/opt/homebrew\n", ""
        if cmd[:3] == ["npm", "install", "-g"]:
            if self.fail:
                return 1, "", "npm error EACCES"
            if not self.stays_old:
                self.installed["oh"] = cmd[3].split("@")[1]
            if self.touch:
                self.touch()
            return 0, "added 1 package", ""
        raise AssertionError(f"unexpected {cmd}")

    def fetch(self, url):
        return {"time": {self.latest: self.published}}


class ApplyFlow(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)
        self.kept = self.root / "kept.txt"
        self.kept.write_text("keep\n", encoding="utf-8")
        self.tools = {"npm": [{"name": "oh"}, {"name": "second"}]}

    def tearDown(self):
        self.folder.cleanup()

    def env(self, host, tools=None, checks=None, age_hours=24):
        policy = {
            "age": {"source": "mise:minimum_release_age", "advisories": ["osv"]},
            "execution": {"actors": ["host-supply-chain"], "state_dir": str(self.root / "state")},
            "preflight": {
                "max_swap_used_gib": 32,
                "memory_pressure_level": 1,
                "host_admission_dir": str(self.root / "admission"),
                "proof_bound_tools": [],
                "coordinate": [],
            },
        }
        if checks:
            policy["checks"] = checks
        catalog = load(self.root / "catalog", tools or self.tools, policy)
        return plan.Env(
            catalog=catalog,
            state_dir=self.root / "state",
            run=host.run,
            fetch=host.fetch,
            post=lambda url, payload: {"vulns": []},
            gh=lambda path: [],
            now=NOW,
            age_hours=age_hours,
        )

    def make_plan(self, env, request=None, targets=("npm:oh",)):
        request = request or {"kind": "upgrade", "targets": list(targets), "packages": []}
        built = plan.build(env, request)
        path = plan.write(env, built)
        return built, path

    def test_a_passing_apply_writes_a_receipt(self):
        host = Host()
        http_ok = []
        env = self.env(
            host,
            checks=[{"kind": "http", "url": "http://127.0.0.1:9/health", "when": ["npm:oh"]}],
        )
        built, path = self.make_plan(env)
        with unittest.mock.patch.object(
            applying, "fetch_status", lambda url: http_ok.append(url) or 200
        ):
            result = applying.run(
                env, str(path), built["digest"], "host-supply-chain", frozenset(), ""
            )
        self.assertEqual(result["status"], "ok")
        folder = Path(result["receipt_dir"])
        receipt = json.loads((folder / "receipt.json").read_text())
        self.assertEqual(receipt["status"], "ok")
        self.assertEqual(receipt["plan_digest"], built["digest"])
        self.assertEqual(receipt["actor"], "host-supply-chain")
        (action,) = receipt["actions"]
        self.assertEqual((action["key"], action["status"], action["exit"]), ("npm:oh", "ok", 0))
        self.assertEqual(action["state"], {"installed": "1.0.0"})
        self.assertEqual(action["verify"], {"ok": True, "detail": "oh 2.0.0"})
        self.assertIn("added 1 package", action["stdout"])
        self.assertEqual(receipt["checks"][0]["ok"], True)
        self.assertEqual(http_ok, ["http://127.0.0.1:9/health"])
        self.assertTrue((folder / "plan.json").is_file())
        self.assertIn("Receipt", applying.report(result))
        self.assertEqual(host.installed["oh"], "2.0.0")

    def test_checks_unchanged_and_match_by_pattern(self):
        host = Host(touch=lambda: self.kept.write_text("changed\n", encoding="utf-8"))
        env = self.env(
            host,
            checks=[{"kind": "unchanged", "paths": [str(self.kept)], "when": ["npm:*"]}],
        )
        built, path = self.make_plan(env)
        result = applying.run(
            env, built["digest"], built["digest"], "host-supply-chain", frozenset(), ""
        )
        self.assertEqual(result["status"], "check_failed")
        self.assertFalse(result["checks"][0]["ok"])
        self.assertIn("changed:", result["checks"][0]["detail"])
        self.assertIn("Apply never rolls back by itself", applying.report(result))

    def test_refused_gate_leaves_no_receipt(self):
        host = Host(published=YOUNG)
        env = self.env(host)
        built, path = self.make_plan(env)
        result = applying.run(env, str(path), built["digest"], "host-supply-chain", frozenset(), "")
        self.assertEqual(result["status"], "refused")
        self.assertIn("age", [g["gate"] for g in result["gates"] if not g["ok"]])
        self.assertFalse((self.root / "state" / "receipts").exists())
        self.assertFalse(any(c[:3] == ["npm", "install", "-g"] for c in host.calls))
        self.assertIn("Refused before changing anything", applying.report(result))
        acked = applying.run(
            env,
            built["digest"],
            built["digest"],
            "host-supply-chain",
            frozenset({"age"}),
            "现在就升",
        )
        self.assertEqual(acked["status"], "ok")
        receipt = json.loads((Path(acked["receipt_dir"]) / "receipt.json").read_text())
        self.assertEqual(receipt["acks"], ["age"])
        self.assertEqual(receipt["owner_words"], "现在就升")

    def test_digest_binding_and_stale_plan(self):
        host = Host()
        env = self.env(host)
        built, path = self.make_plan(env)
        with self.assertRaisesRegex(applying.ApplyError, "does not match"):
            applying.run(env, str(path), "0" * 64, "host-supply-chain", frozenset(), "")
        altered = json.loads(path.read_text())
        altered["actions"][0]["to"] = "9.9.9"
        path.write_text(json.dumps(altered))
        with self.assertRaisesRegex(applying.ApplyError, "altered"):
            applying.run(env, str(path), built["digest"], "host-supply-chain", frozenset(), "")
        fresh_path = plan.write(env, plan.build(env, built["request"]))
        host.latest = "3.0.0"
        result = applying.run(
            env, str(fresh_path), built["digest"], "host-supply-chain", frozenset(), ""
        )
        self.assertEqual(result["status"], "plan_stale")
        self.assertIn("Plan again", applying.report(result))
        with self.assertRaisesRegex(applying.ApplyError, "matches 0"):
            applying.load(env, "deadbeef")

    def test_digest_prefix_resolves(self):
        host = Host()
        env = self.env(host)
        built, _ = self.make_plan(env)
        loaded = applying.load(env, built["digest"][:12])
        self.assertEqual(loaded["digest"], built["digest"])

    def test_first_failure_stops_and_lists_the_rest(self):
        host = Host()
        env = self.env(host, tools={"npm": [{"name": "oh"}]})
        built, path = self.make_plan(env)
        host.fail = True
        result = applying.run(env, str(path), built["digest"], "host-supply-chain", frozenset(), "")
        self.assertEqual(result["status"], "failed")
        self.assertEqual([a["status"] for a in result["actions"]], ["failed"])
        self.assertIn("EACCES", result["actions"][0]["stderr"])
        self.assertIn("Plan rollback", applying.report(result))
        self.assertEqual(result["checks"], [])

    def test_verify_failure_is_recorded(self):
        host = Host(stays_old=True)
        env = self.env(host)
        built, path = self.make_plan(env)
        result = applying.run(env, str(path), built["digest"], "host-supply-chain", frozenset(), "")
        self.assertEqual(result["status"], "verify_failed")
        self.assertEqual(result["actions"][0]["status"], "verify_failed")
        self.assertIn("wanted 2.0.0", result["actions"][0]["verify"]["detail"])

    def test_two_actions_second_not_run_after_failure(self):
        host = Host()
        host.installed["second"] = "5.0.0"
        original = host.run

        def run(cmd, timeout, env=None):
            if cmd[:2] == ["npm", "outdated"]:
                data = {
                    "oh": {"current": "1.0.0", "wanted": "2.0.0", "latest": "2.0.0"},
                    "second": {"current": "5.0.0", "wanted": "6.0.0", "latest": "6.0.0"},
                }
                return 1, json.dumps(data), ""
            if cmd[:4] == ["npm", "install", "-g", "oh@2.0.0"]:
                return 1, "", "boom"
            return original(cmd, timeout, env)

        host.run = run
        host.fetch = lambda url: {"time": {"2.0.0": OLD, "6.0.0": OLD}}
        env = self.env(host)
        built, path = self.make_plan(env, targets=("npm:oh", "npm:second"))
        result = applying.run(env, str(path), built["digest"], "host-supply-chain", frozenset(), "")
        self.assertEqual(result["status"], "failed")
        self.assertEqual([a["status"] for a in result["actions"]], ["failed", "not_run"])

    def test_rollback_plan_and_apply_for_npm(self):
        host = Host()
        env = self.env(host, tools={"npm": [{"name": "oh"}]})
        built, path = self.make_plan(env)
        applied = applying.run(
            env, str(path), built["digest"], "host-supply-chain", frozenset(), ""
        )
        self.assertEqual(applied["status"], "ok")
        rb = plan.build(env, {"kind": "rollback", "receipt": applied["id"]})
        (action,) = rb["actions"]
        self.assertEqual(action["command"], ["npm", "install", "-g", "oh@1.0.0"])
        self.assertEqual(rb["actions"][0]["to"], "1.0.0")
        rb_path = plan.write(env, rb)
        host.latest = "1.0.0"
        back = applying.run(env, str(rb_path), rb["digest"], "host-supply-chain", frozenset(), "")
        self.assertEqual(back["status"], "ok")
        self.assertEqual(host.installed["oh"], "1.0.0")
        first = json.loads((Path(applied["receipt_dir"]) / "receipt.json").read_text())
        self.assertEqual(first["status"], "ok")
        self.assertNotEqual(back["id"], applied["id"])


class Verify(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def env(self, run, tools=None):
        return plan.Env(
            catalog=load(
                self.root / "catalog",
                tools
                or {
                    "uv": [{"name": "alpha"}],
                    "mise": [{"name": "github:a/b", "version": "latest"}],
                },
                {"age": {"source": "mise:minimum_release_age"}, "execution": {"actors": ["a"]}},
            ),
            state_dir=self.root / "state",
            run=run,
            fetch=lambda u: {},
            post=lambda u, p: {},
            gh=lambda p: [],
            now=NOW,
            age_hours=24,
        )

    def test_uv_upgrade_verify(self):
        folder = self.root / "tools"
        (folder / "alpha").mkdir(parents=True)
        receipt = '[tool]\nrequirements = [{ name = "alpha", specifier = "==2.0.0" }]\n'
        (folder / "alpha" / "uv-receipt.toml").write_text(receipt)
        pins = "alpha==2.0.0\nbeta==1.0.0"
        replies = {
            ("uv", "tool", "list"): (0, "alpha v2.0.0\n", ""),
            ("uv", "pip", "freeze"): (0, pins + "\n", ""),
        }
        action = {
            "channel": "uv",
            "name": "alpha",
            "verify": {
                "installed": "2.0.0",
                "requirement": "alpha==2.0.0",
                "pins_sha256": hashlib.sha256(pins.encode()).hexdigest(),
                "name": "alpha",
                "folder": str(folder),
            },
        }
        env = self.env(
            lambda cmd, t, e=None: replies[tuple(cmd[:3] if cmd[1] != "pip" else cmd[:3])]
        )
        self.assertTrue(applying.verify(env, action)[0])
        wrong = {**action, "verify": {**action["verify"], "installed": "1.0.0"}}
        self.assertIn("installed 2.0.0", applying.verify(env, wrong)[1])
        drift = {**action, "verify": {**action["verify"], "pins_sha256": "0" * 64}}
        self.assertIn("differs from the resolved pins", applying.verify(env, drift)[1])
        (folder / "alpha" / "uv-receipt.toml").write_text(
            '[tool]\nrequirements = [{ name = "alpha", specifier = "==1.0.0" }]\n'
        )
        self.assertIn("receipt requirement", applying.verify(env, action)[1])

    def test_uv_rollback_verify_compares_bytes(self):
        folder = self.root / "tools"
        (folder / "alpha").mkdir(parents=True)
        text = '[tool]\nrequirements = [{ name = "alpha", specifier = "==1.0.0" }]\n'
        (folder / "alpha" / "uv-receipt.toml").write_text(text)
        frozen = "alpha==1.0.0\n"
        replies = {
            ("uv", "tool", "list"): (0, "alpha v1.0.0\n", ""),
            ("uv", "pip", "freeze"): (0, frozen, ""),
        }
        action = {
            "channel": "uv",
            "verify": {
                "installed": "1.0.0",
                "receipt_sha256": hashlib.sha256(text.encode()).hexdigest(),
                "freeze_sha256": hashlib.sha256(frozen.encode()).hexdigest(),
                "name": "alpha",
                "folder": str(folder),
            },
        }
        env = self.env(lambda cmd, t, e=None: replies[tuple(cmd[:3])])
        self.assertIn("byte-identical", applying.verify(env, action)[1])
        (folder / "alpha" / "uv-receipt.toml").write_text(text + "\n")
        self.assertIn("not byte-identical", applying.verify(env, action)[1])

    def test_mise_verify(self):
        config = self.root / "mise.toml"
        config.write_text('[tools]\n"github:a/b" = "0.31.0"\n')
        rows = {
            "github:a/b": [{"version": "0.31.0", "requested_version": "0.31.0", "installed": True}]
        }
        replies = {
            ("mise", "ls"): (0, json.dumps(rows), ""),
            ("mise", "-C"): (
                0,
                json.dumps([{"path": str(config), "tools": {"github:a/b": "0.31.0"}}]),
                "",
            ),
        }
        env = self.env(
            lambda cmd, t, e=None: replies[tuple(cmd[:2]) if cmd[1] != "ls" else ("mise", "ls")]
        )
        action = {
            "channel": "mise",
            "verify": {"installed": "0.31.0", "requested": "0.31.0", "name": "github:a/b"},
        }
        self.assertIn("0.31.0", applying.verify(env, action)[1])
        pinned = {**action, "verify": {**action["verify"], "requested": "latest"}}
        self.assertIn("requested 0.31.0", applying.verify(env, pinned)[1])
        saved = {
            **action,
            "verify": {**action["verify"], "config_sha256": hashlib.sha256(b"other").hexdigest()},
        }
        self.assertIn("differs from the config", applying.verify(env, saved)[1])
        unknown = {"channel": "go", "verify": {}}
        self.assertIn("no verify", applying.verify(env, unknown)[1])

    def test_npm_verify_and_snapshot(self):
        env = self.env(
            lambda cmd, t, e=None: (
                0,
                json.dumps({"dependencies": {"oh": {"version": "2.0.0"}}}),
                "",
            )
        )
        action = {"channel": "npm", "verify": {"installed": "2.0.0", "name": "oh"}}
        self.assertEqual(applying.verify(env, action), (True, "oh 2.0.0"))
        self.assertEqual(
            applying.snapshot([str(self.root / "none"), str(self.root)]),
            {str(self.root / "none"): None, str(self.root): None},
        )
        listed = self.root / "f.txt"
        listed.write_text("x")
        self.assertEqual(
            list(applying.snapshot([str(listed)]).values()), [hashlib.sha256(b"x").hexdigest()]
        )

    def test_homebrew_verify_reads_the_version_and_bundles(self):
        bundle = self.root / "Applications" / "Orca.app"
        bundle.mkdir(parents=True)
        replies = {
            ("brew", "list", "--versions", "--formula", "jq"): (0, "jq 1.8\n", ""),
            ("brew", "list", "--versions", "--formula", "old"): (0, "old 1.7\n", ""),
            ("brew", "list", "--versions", "--formula", "gone"): (1, "", "No such formula"),
            ("brew", "list", "--versions", "--cask", "orca"): (0, "orca 1.4.1\n", ""),
        }
        env = self.env(lambda cmd, t, e=None: replies[tuple(cmd[: len(cmd)])])
        formula = {
            "channel": "formula",
            "verify": {"installed": "1.8", "name": "jq", "kind": "formula"},
        }
        self.assertEqual(applying.verify(env, formula), (True, "jq 1.8"))
        stale = {
            "channel": "formula",
            "verify": {"installed": "1.8", "name": "old", "kind": "formula"},
        }
        self.assertIn("installed 1.7, wanted 1.8", applying.verify(env, stale)[1])
        absent = {
            "channel": "formula",
            "verify": {"installed": "1.8", "name": "gone", "kind": "formula"},
        }
        self.assertIn("installed None", applying.verify(env, absent)[1])
        cask = {
            "channel": "cask",
            "verify": {
                "installed": "1.4.1",
                "name": "orca",
                "kind": "cask",
                "bundles": [str(bundle)],
            },
        }
        self.assertEqual(applying.verify(env, cask), (True, "orca 1.4.1, 1 bundle(s) present"))
        missing = {**cask, "verify": {**cask["verify"], "bundles": [str(self.root / "Gone.app")]}}
        self.assertIn("missing bundle(s)", applying.verify(env, missing)[1])

    def test_homebrew_failure_report_names_the_keg_not_a_rollback(self):
        result = {
            "id": "r1",
            "status": "failed",
            "gates": [],
            "checks": [],
            "actions": [
                {
                    "key": "formula:jq",
                    "channel": "formula",
                    "state": {"installed": "1.7", "keg": "/opt/homebrew/Cellar/jq/1.7"},
                    "status": "failed",
                    "from": "1.7",
                    "to": "1.8",
                    "exit": 1,
                    "stderr": "boom",
                }
            ],
        }
        text = applying.report(result)
        self.assertIn("Homebrew rollback is not offered on this host", text)
        self.assertIn("/opt/homebrew/Cellar/jq/1.7", text)
        self.assertNotIn("Plan rollback", text)
        mixed = {
            **result,
            "actions": [
                {
                    "key": "uv:tool",
                    "channel": "uv",
                    "state": {"installed": "1.0"},
                    "status": "ok",
                    "from": "1.0",
                    "to": "1.1",
                },
                {
                    "key": "formula:jq",
                    "channel": "formula",
                    "state": {"installed": "1.7", "keg": "/opt/homebrew/Cellar/jq/1.7"},
                    "status": "failed",
                    "from": "1.7",
                    "to": "1.8",
                    "exit": 1,
                    "stderr": "boom",
                },
                {
                    "key": "formula:just",
                    "channel": "formula",
                    "state": {"installed": "1.59", "keg": "/opt/homebrew/Cellar/just/1.59"},
                    "status": "not_run",
                    "from": "1.59",
                    "to": "1.60",
                },
            ],
        }
        mixed_text = applying.report(mixed)
        undo = mixed_text.split("Apply stopped", 1)[1]
        self.assertIn("Plan rollback r1 to undo the other actions.", undo)
        self.assertIn("/opt/homebrew/Cellar/jq/1.7", undo)
        self.assertNotIn("/opt/homebrew/Cellar/just/1.59", undo)


if __name__ == "__main__":
    unittest.main()
