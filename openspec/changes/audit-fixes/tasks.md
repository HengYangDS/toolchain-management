## 1. npm release age in the plan

- [x] 1.1 Give npm's 0-h release-age environment one name and pass it from the census and `_plan_npm`; drop `npm` from `MAY_HIDE`; and exclude only the action's own package from npm's age when it installs; done when a plan test sees a young npm action with its publish time and advisory input, an age-gate test refuses the young action, and an apply test sees the install environment.
- [x] 1.2 Name the rule in the plan-and-apply specification and the upgrade guide; done when a test of the named target with no newer version reads the shorter note.

## 2. Unreadable package-manager output

- [x] 2.1 Add `process.parse_json` and use it for npm outdated, mise `ls`, mise `config ls`, pnpm `ls` and mas; catch `ValueError` on both uv receipt reads; done when tests for each reader and for an unreadable uv receipt pass, and the CLI exits 2 naming `npm outdated` on an invalid npm answer.
- [x] 2.2 Name the rule in the plan-and-apply specification; done when OpenSpec validation passes.

## 3. Smaller fixes

- [x] 3.1 Read `brew outdated` once in `_upgrade` and pass the records to `_plan_homebrew`; done when a plan covering formula and cask calls `brew outdated` once.
- [x] 3.2 Remove the redundant report condition, keep only the keys in `_proof_bound`, keep one mise global-listing name, move the no-rollback channel reasons to one table used by both the rollback planner and the apply report, and refuse a uv receipt without the tool's own requirement; done when the existing tests pass unchanged except the rollout of these names.

## 4. Verification

- [ ] 4.1 Run `mise run check`; done when the suite, coverage, OpenSpec validation and Prettier pass.
- [x] 4.2 Have a reviewer who has not seen the Change read the whole diff; done when each finding is answered in code or in the design.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub, and reinstall the `toolchain` uv tool.
