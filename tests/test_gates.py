"""The gates: swap and pressure readings, tickets, in-use probes, age and acknowledgements."""

import re
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

from support import load, runner

from toolchain_management import gates

NOW = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)
POLICY = {
    "age": {"source": "mise:minimum_release_age"},
    "execution": {"actors": ["host-supply-chain"], "state_dir": "/tmp/state"},
    "preflight": {
        "max_swap_used_gib": 32,
        "memory_pressure_level": 1,
        "host_admission_dir": "/tmp/admission",
        "proof_bound_tools": ["formula:uv"],
        "coordinate": ["formula:uv"],
    },
}
SWAP_OK = ("sysctl", "vm.swapusage")
PRESSURE = ("sysctl", "kern.memorystatus_vm_pressure_level")
PGREP = ("pgrep", "-f")


def action(key="uv:x", **extra):
    channel, name = key.split(":", 1)
    base = {
        "channel": channel,
        "kind": "upgrade",
        "key": key,
        "name": name,
        "from": "1.0.0",
        "to": "2.0.0",
        "published": (NOW - timedelta(hours=48)).isoformat(),
        "advisories": [],
        "exempt": False,
        "in_use_paths": ["/tools/" + name],
    }
    base.update(extra)
    return base


class Readings(unittest.TestCase):
    def test_parse_swap_units(self):
        self.assertEqual(
            gates.parse_swap("vm.swapusage: total = 2048M  used = 512M  free = 1536M"),
            (2.0, 0.5),
        )
        self.assertEqual(gates.parse_swap("total = 1.50G used = 0.25G"), (1.5, 0.25))
        with self.assertRaises(ValueError):
            gates.parse_swap("garbage")

    def test_memory_passes_and_refuses(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        catalog = load(Path(folder.name), {}, POLICY)
        ok_run = runner(
            {
                SWAP_OK: (0, "total = 2.00G  used = 1.90G  free = 0.10G", ""),
                PRESSURE: (0, "kern.memorystatus_vm_pressure_level: 1\n", ""),
            }
        )
        ok, detail = gates.memory(catalog.policy, ok_run)
        self.assertTrue(ok, detail)
        self.assertIn("limit 32", detail)
        busy = runner(
            {
                SWAP_OK: (0, "total = 40.00G  used = 32.00G  free = 8.00G", ""),
                PRESSURE: (0, "kern.memorystatus_vm_pressure_level: 1\n", ""),
            }
        )
        self.assertFalse(gates.memory(catalog.policy, busy)[0])
        warn = runner(
            {
                SWAP_OK: (0, "total = 4.00G  used = 0.10G  free = 3.90G", ""),
                PRESSURE: (0, "kern.memorystatus_vm_pressure_level: 2\n", ""),
            }
        )
        self.assertFalse(gates.memory(catalog.policy, warn)[0])
        self.assertFalse(gates.memory(catalog.policy, runner({SWAP_OK: (1, "", "denied")}))[0])

    def test_tickets_read_json_files(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(gates.tickets(Path(folder) / "missing"), [])
            (Path(folder) / "a.json").write_text('{"owner": "s1"}', encoding="utf-8")
            (Path(folder) / "b.json").write_text("not json", encoding="utf-8")
            found = gates.tickets(Path(folder))
        self.assertEqual(found[0], {"owner": "s1"})
        self.assertEqual(found[1], {"file": "b.json"})

    def test_in_use_probe(self):
        seen = []
        run = runner({PGREP: (0, "11\n12\n", "")}, seen)
        self.assertEqual(gates.in_use(["/tools/x"], run), ([11, 12], None))
        self.assertEqual(seen[0], ["pgrep", "-f", "/tools/x"])
        quiet = runner({PGREP: (1, "", "")})
        self.assertEqual(gates.in_use(["/tools/x"], quiet), ([], None))
        broken = runner({PGREP: (2, "", "bad pattern")})
        pids, error = gates.in_use(["/tools/x"], broken)
        self.assertEqual(pids, [])
        self.assertIn("pgrep failed", error)

    def test_age_ok(self):
        self.assertTrue(gates.age_ok(action(), NOW, 24))
        self.assertFalse(
            gates.age_ok(action(published=(NOW - timedelta(hours=1)).isoformat()), NOW, 24)
        )
        self.assertIsNone(gates.age_ok(action(published=None), NOW, 24))

    def test_lsof_loaded_matches_keg_text_files(self):
        out = (
            "COMMAND PID USER FD TYPE DEVICE SIZE/OFF NODE NAME\n"
            "just 77 yheng txt REG 1,2 100 9 /opt/homebrew/Cellar/just/1.60.0/bin/just\n"
            "zsh 78 yheng txt REG 1,2 100 9 /bin/zsh\n"
            "bad line\n"
        )
        seen = []
        run = runner({("lsof", "-nP", "-d", "txt"): (0, out, "")}, seen)
        self.assertEqual(
            gates.lsof_loaded(["/opt/homebrew/Cellar/just/1.60.0"], run),
            ([(77, "/opt/homebrew/Cellar/just/1.60.0")], None),
        )
        self.assertEqual(seen[0], ["lsof", "-nP", "-d", "txt"])
        self.assertEqual(gates.lsof_loaded([], run), ([], None))
        self.assertEqual(gates.lsof_loaded(["/k"], runner({("lsof",): (1, "", "")})), ([], None))
        pids, error = gates.lsof_loaded(["/k"], runner({("lsof",): (2, "", "lsof: bad")}))
        self.assertEqual(pids, [])
        self.assertIn("lsof failed", error)
        pids, error = gates.lsof_loaded(["/k"], runner({("lsof",): (1, "", "lsof: cannot stat")}))
        self.assertEqual(pids, [])
        self.assertIn("lsof: cannot stat", error)


class Evaluate(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.admission = Path(self.folder.name) / "admission"
        self.admission.mkdir()
        self.policy = {
            **POLICY,
            "preflight": {**POLICY["preflight"], "host_admission_dir": str(self.admission)},
        }

    def tearDown(self):
        self.folder.cleanup()

    def catalog(self, tools):
        return load(Path(self.folder.name) / "catalog", tools, self.policy)

    def evaluate(self, catalog, actions, actor="host-supply-chain", acks=(), words="", extra=None):
        replies = {
            SWAP_OK: (0, "total = 4.00G  used = 0.10G  free = 3.90G", ""),
            PRESSURE: (0, "kern.memorystatus_vm_pressure_level: 1\n", ""),
            PGREP: (1, "", ""),
        }
        replies.update(extra or {})
        return gates.evaluate(
            catalog, actions, actor, frozenset(acks), words, runner(replies), NOW, 24
        )

    def test_a_fresh_upgrade_passes_every_gate(self):
        catalog = self.catalog({"uv": [{"name": "x"}]})
        results = self.evaluate(catalog, [action()])
        self.assertEqual(gates.blocking(results), [])
        self.assertEqual(
            [r["gate"] for r in results],
            [
                "actor",
                "memory",
                "hold",
                "follows",
                "age",
                "in-use",
                "app-running",
                "proof-bound",
                "coordinate",
            ],
        )
        self.assertIn("[pass; needs ack] age:", "\n".join(gates.report(results)))

    def test_actor_hold_and_follows_refuse(self):
        catalog = self.catalog(
            {
                "uv": [{"name": "x", "hold": "owner pinned it"}],
                "npm": [{"name": "dep", "follows": "uv:x"}],
            }
        )
        wrong = self.evaluate(catalog, [action()], actor="intruder")
        self.assertIn("actor", gates.blocking(wrong))
        held = self.evaluate(catalog, [action()])
        self.assertIn("hold", gates.blocking(held))
        follower = self.evaluate(catalog, [action("npm:dep")])
        self.assertIn("follows", gates.blocking(follower))
        both = {"uv": [{"name": "x"}], "npm": [{"name": "dep", "follows": "uv:x"}]}
        self.assertEqual(
            gates.blocking(self.evaluate(self.catalog(both), [action(), action("npm:dep")])), []
        )

    def test_age_needs_an_advisory_an_exemption_or_owner_words(self):
        catalog = self.catalog({"uv": [{"name": "x"}, {"name": "e", "owner_exempt": True}]})
        young = action(published=(NOW - timedelta(hours=2)).isoformat())
        results = {r["gate"]: r for r in self.evaluate(catalog, [young])}
        self.assertFalse(results["age"]["ok"])
        self.assertIn("inside the 24 h release age", results["age"]["detail"])
        bare = {r["gate"]: r for r in self.evaluate(catalog, [young], acks=["age"])}
        self.assertFalse(bare["age"]["ok"])
        self.assertIn("--owner-words", bare["age"]["detail"])
        with_words = {
            r["gate"]: r for r in self.evaluate(catalog, [young], acks=["age"], words="现在就升")
        }
        self.assertTrue(with_words["age"]["ok"])
        self.assertTrue(with_words["age"]["acked"])
        self.assertIn("现在就升", with_words["age"]["detail"])
        advisory = {
            r["gate"]: r
            for r in self.evaluate(catalog, [action(published=None, advisories=["OSV-1"])])
        }
        self.assertTrue(advisory["age"]["ok"])
        exempt = {
            r["gate"]: r
            for r in self.evaluate(catalog, [action("uv:e", published=None, exempt=True)])
        }
        self.assertTrue(exempt["age"]["ok"])
        unknown = {r["gate"]: r for r in self.evaluate(catalog, [action(published=None)])}
        self.assertIn("unknown publish time", unknown["age"]["detail"])

    def test_acks_for_in_use_proof_bound_and_coordinate(self):
        catalog = self.catalog({"formulae": [{"name": "uv"}]})
        pid = {("pgrep", "-f"): (0, "42\n", "")}
        results = {r["gate"]: r for r in self.evaluate(catalog, [action("formula:uv")], extra=pid)}
        self.assertFalse(results["in-use"]["ok"])
        self.assertIn("pid 42", results["in-use"]["detail"])
        acked = {
            r["gate"]: r
            for r in self.evaluate(
                catalog,
                [action("formula:uv")],
                acks=["in-use", "proof-bound", "coordinate"],
                extra=pid,
            )
        }
        self.assertTrue(acked["in-use"]["acked"])
        self.assertEqual(acked["coordinate"]["detail"], "coordinate: formula:uv")
        (self.admission / "t1.json").write_text('{"owner": "session-a"}', encoding="utf-8")
        ticket = {r["gate"]: r for r in self.evaluate(catalog, [action("formula:uv")], extra=pid)}
        self.assertFalse(ticket["proof-bound"]["ok"])
        self.assertIn("session-a", ticket["proof-bound"]["detail"])

    def test_rollback_only_runs_automatic_and_in_use_gates(self):
        catalog = self.catalog({"uv": [{"name": "x", "hold": "pinned"}]})
        rollback = {**action(kind="rollback"), "published": None}
        results = self.evaluate(catalog, [rollback])
        self.assertEqual(gates.blocking(results), [])
        states = {r["gate"]: r["ok"] for r in results}
        self.assertTrue(states["hold"])
        self.assertTrue(states["age"])

    def test_formula_keg_probe_merges_lsof_into_in_use(self):
        catalog = self.catalog({"formulae": [{"name": "just"}]})
        keg = "/opt/homebrew/Cellar/just/1.60.0"
        formula = action("formula:just", in_use_paths=[keg], in_use_lsof=[keg])
        lsof = (
            "COMMAND PID USER FD TYPE DEVICE SIZE/OFF NODE NAME\n"
            f"just 91 yheng txt REG 1,2 100 9 {keg}/bin/just\n"
        )
        results = {
            r["gate"]: r
            for r in self.evaluate(
                catalog,
                [formula],
                extra={PGREP: (1, "", ""), ("lsof",): (0, lsof, "")},
            )
        }
        self.assertFalse(results["in-use"]["ok"])
        self.assertIn("pid 91 (formula:just)", results["in-use"]["detail"])
        acked = {
            r["gate"]: r
            for r in self.evaluate(
                catalog,
                [formula],
                acks=["in-use"],
                extra={PGREP: (1, "", ""), ("lsof",): (0, lsof, "")},
            )
        }
        self.assertTrue(acked["in-use"]["acked"])

    def judge_apps(self, processes, lsof=(0, "", ""), pgrep=1):
        """The gate over two cask actions, with pgrep's pattern applied to the command lines."""

        def run(cmd, timeout, env=None):
            if cmd[0] == "lsof":
                return lsof
            self.assertEqual(cmd[:3], ["pgrep", "-a", "-f"])
            pids = [str(pid) for pid, line in processes.items() if re.search(cmd[3], line)]
            return (0, "\n".join(pids) + "\n", "") if pids else (pgrep, "", "")

        orca = action("cask:orca", app_bundles=["/Applications/Orca.app"])
        other = action("cask:x", app_bundles=["/Applications/My App.app", "/Applications/文心.app"])
        return gates._app_running([orca, other], run)

    def test_app_running_refuses_a_running_cask_app(self):
        loaded = "node 9 me txt REG 1,14 1 2 /Applications/Orca.app/Contents/bin/node\n"
        running = self.judge_apps(
            {
                5: "/Applications/Orca.app/Contents/MacOS/Orca --flag",
                6: "/Applications/My App.app/Contents/Helpers/My Helper",
                7: "/Applications/文心.app/Contents/MacOS/文心",
                8: "/bin/bash -l /Applications/Orca.app/Contents/MacOS/watchdog",
            },
            lsof=(0, loaded, ""),
        )
        self.assertFalse(running["ok"])
        self.assertTrue(running["automatic"])
        self.assertEqual(
            running["detail"],
            "running: pid 5 (/Applications/Orca.app), pid 6 (/Applications/My App.app), "
            "pid 7 (/Applications/文心.app), pid 8 (/Applications/Orca.app), "
            "pid 9 (/Applications/Orca.app)",
        )

    def test_app_running_passes_a_process_that_only_names_the_app(self):
        elsewhere = {
            5: "/Users/x/Library/Application Support/orca/Orca Agents --size=4 "
            "/Users/x/daemon.js --entry-path /Applications/Orca.app/Contents/Resources/d.js",
            6: "/Applications/Orca.app.old/Contents/MacOS/Orca",
            7: "/Backup/Applications/Orca.app/Contents/MacOS/Orca",
        }
        self.assertTrue(self.judge_apps(elsewhere)["ok"])
        mapped = (
            "Notif 8 me txt REG 1,14 1 2 /System/NotificationCenter\n"
            "Notif 8 me txt REG 1,14 1 2 /Applications/Orca.app/Contents/Resources/a.strings\n"
        )
        self.assertTrue(self.judge_apps(elsewhere, lsof=(0, mapped, ""))["ok"])
        self.assertTrue(gates._app_running([action()], runner({}))["ok"])

    def test_app_running_refuses_when_a_probe_fails(self):
        self.assertIn("pgrep failed", self.judge_apps({}, pgrep=2)["detail"])
        failed = self.judge_apps({}, lsof=(1, "", "no kernel access"))
        self.assertFalse(failed["ok"])
        self.assertIn("lsof failed", failed["detail"])

    def test_missing_preflight_refuses_memory_and_policy_gates(self):
        catalog = load(
            Path(self.folder.name) / "plain",
            {},
            {"age": POLICY["age"], "execution": POLICY["execution"]},
        )
        results = {
            r["gate"]: r
            for r in gates.evaluate(
                catalog,
                [action()],
                "host-supply-chain",
                frozenset(),
                "",
                runner({PGREP: (1, "", "")}),
                NOW,
                24,
            )
        }
        self.assertFalse(results["memory"]["ok"])
        self.assertFalse(results["proof-bound"]["ok"])
        self.assertFalse(results["coordinate"]["ok"])
