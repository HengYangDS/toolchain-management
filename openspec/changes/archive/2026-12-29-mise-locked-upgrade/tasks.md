## 1. Move a locked mise global through its lockfile

- [x] 1.1 In `channels/mise.py`, add the command builder and read locked mode; use it in `plan_upgrade._plan_mise` and `plan_rollback._mise_rollback`; done when a global mise tool with a global lockfile plans `mise lock --global` then `mise use --global` and one without plans the `use` alone (tests/test_plan_channels.py: 14 passed).
- [x] 1.2 Update `docs/guides/upgrade.md` step 7, `CHANGELOG.md` Unreleased and the `plan-and-apply` spec delta; done when Prettier and OpenSpec validation pass (5 passed).

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass (rc=0, 219 tests, 95.36% coverage).

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
