## 1. Run a mise global command from the home directory

- [x] 1.1 In `channels/mise.py`, build the global `use` and `lock` commands as `mise -C <home> ...`; done when the mise plan tests expect the home-directory form for the lock-first and use-alone branches and for rollback (tests/test_plan_channels.py: 15 passed; tests/test_plan_helpers.py updated).
- [x] 1.2 Update `docs/guides/upgrade.md` step 7, `CHANGELOG.md` Unreleased and the `plan-and-apply` spec delta; done when Prettier and OpenSpec validation pass (5 passed).

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass (rc=0, 220 tests, 94.96% coverage).

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
