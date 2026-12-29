## 1. Run the use alone when the request differs

- [x] 1.1 In `channels/mise.py`, make `upgrade_commands` take the current request and add `mise lock --global` only when the request equals the version asked for; pass it from `plan_upgrade._plan_mise` and `plan_rollback._mise_rollback`; done when tests cover a differing request (single use) and a matching request (lock then use) for upgrade and rollback (tests/test_plan_channels.py: 15 passed).
- [x] 1.2 Update `docs/guides/upgrade.md` step 7, `CHANGELOG.md` Unreleased and the `plan-and-apply` spec delta; done when Prettier and OpenSpec validation pass (5 passed).

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass (rc=0, 220 tests, 95.36% coverage).

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
