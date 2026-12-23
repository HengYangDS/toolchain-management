"""Plan builders for Go tools, with the host replaced."""

import json
import tempfile
import unittest
from pathlib import Path

from plan_fixtures import OLD, env_for

from toolchain_management import plan


class GoChannel(unittest.TestCase):
    NAME = "github.com/Hyaxia/blogwatcher/cmd/blogwatcher"
    MODULE = "github.com/Hyaxia/blogwatcher"

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)
        self.gobin = self.root / "go" / "bin"
        self.gobin.mkdir(parents=True)
        self.binary = self.gobin / "blogwatcher"
        self.binary.write_text("x", encoding="utf-8")

    def tearDown(self):
        self.folder.cleanup()

    def build_info(self, version="v0.0.4"):
        return (
            f"{self.binary}: go1.27.5\n\tpath\t{self.NAME}\n"
            f"\tmod\t{self.MODULE}\t{version}\th1:abc=\n"
        )

    def go_env(self, latest="v0.1.0", published=OLD, version="v0.0.4", tools=None, proxy=None):
        replies = {
            ("go", "env", "GOBIN", "GOPATH"): (0, f"{self.gobin}\n{self.root / 'go'}\n", ""),
            ("go", "env", "GOPROXY"): (0, (proxy or "https://proxy.golang.org,direct") + "\n", ""),
            ("go", "version", "-m"): (0, self.build_info(version), ""),
        }
        posts = []

        def fetch(url):
            assert url == "https://proxy.golang.org/github.com/!hyaxia/blogwatcher/@latest", url
            return {"Version": latest, "Time": published}

        def post(url, payload):
            posts.append(payload)
            return {"vulns": [{"id": "GO-2026-1"}]}

        env = env_for(
            self.root,
            {"go": tools if tools is not None else [{"name": self.NAME}]},
            replies=replies,
            fetch=fetch,
            post=post,
        )
        return env, posts

    def test_an_older_latest_plans_nothing(self):
        result = self.go_env(latest="v0.0.3")
        env = result[0] if isinstance(result, tuple) else result
        request = {"kind": "upgrade", "targets": [f"go:{self.NAME}"], "packages": []}
        self.assertEqual(plan.build(env, request)["actions"], [])

    def test_go_upgrade(self):
        env, posts = self.go_env()
        built = plan.build(env, {"kind": "upgrade", "targets": [f"go:{self.NAME}"], "packages": []})
        (action,) = built["actions"]
        self.assertEqual(
            (action["key"], action["from"], action["to"]), (f"go:{self.NAME}", "v0.0.4", "v0.1.0")
        )
        self.assertEqual(action["commands"], [["go", "install", f"{self.NAME}@v0.1.0"]])
        self.assertEqual(action["published"], OLD)
        self.assertEqual(action["in_use_paths"], [str(self.binary)])
        self.assertEqual(action["verify"]["binary"], str(self.binary))
        self.assertEqual(posts, [])
        self.assertEqual(env.run(["go", "version", "-m", str(self.binary)], 30, None)[0], 0)

    def test_go_up_to_date_and_refusals(self):
        env, _ = self.go_env(latest="v0.0.4")
        self.assertEqual(
            plan.build(env, {"kind": "upgrade", "targets": [], "packages": []})["actions"], []
        )
        env, _ = self.go_env(tools=[])
        with self.assertRaises(plan.PlanError) as ctx:
            plan.build(env, {"kind": "upgrade", "targets": [f"go:{self.NAME}"], "packages": []})
        self.assertIn("not declared", str(ctx.exception))
        env, _ = self.go_env()
        with self.assertRaises(plan.PlanError) as ctx:
            plan.build(env, {"kind": "upgrade", "targets": ["tap:steipete/tap"], "packages": []})
        self.assertIn("must be <channel>:<name>", str(ctx.exception))
        self.binary.unlink()
        with self.assertRaises(plan.PlanError) as ctx:
            plan.build(env, {"kind": "upgrade", "targets": [f"go:{self.NAME}"], "packages": []})
        self.assertIn("not installed", str(ctx.exception))
        self.binary.write_text("x", encoding="utf-8")
        env, _ = self.go_env(version="(devel)")
        with self.assertRaises(plan.PlanError) as ctx:
            plan.build(env, {"kind": "upgrade", "targets": [f"go:{self.NAME}"], "packages": []})
        self.assertIn("no released module version", str(ctx.exception))

    def test_go_young_release_queries_go_advisories(self):
        env, posts = self.go_env(published="2026-12-19T08:00:00Z")
        built = plan.build(env, {"kind": "upgrade", "targets": [f"go:{self.NAME}"], "packages": []})
        (action,) = built["actions"]
        self.assertEqual(action["advisories"], ["GO-2026-1"])
        self.assertEqual(
            posts,
            [{"version": "v0.1.0", "package": {"name": self.MODULE, "ecosystem": "Go"}}],
        )

    def test_go_rollback_reinstalls_the_previous_version(self):
        env, _ = self.go_env(version="v0.1.0")
        folder = env.state_dir / "receipts" / "r6"
        folder.mkdir(parents=True)
        (folder / "receipt.json").write_text(
            json.dumps(
                {
                    "id": "r6",
                    "actions": [
                        {
                            "channel": "go",
                            "name": self.NAME,
                            "from": "v0.0.4",
                            "to": "v0.1.0",
                            "status": "ok",
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        (action,) = plan.build(env, {"kind": "rollback", "receipt": "r6"})["actions"]
        self.assertEqual(action["commands"], [["go", "install", f"{self.NAME}@v0.0.4"]])
        self.assertEqual((action["from"], action["to"]), ("v0.1.0", "v0.0.4"))
        self.assertEqual(action["verify"]["installed"], "v0.0.4")
        self.assertEqual(action["in_use_paths"], [str(self.binary)])


if __name__ == "__main__":
    unittest.main()
