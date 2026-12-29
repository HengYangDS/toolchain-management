## 1. Run a mise global command from the home directory

- [ ] 1.1 In `channels/mise.py`, build the global `use` and `lock` commands as `mise -C <home> ...`; done when the mise plan tests expect the home-directory form for the lock-first and use-alone branches and for rollback.
- [ ] 1.2 Update `docs/guides/upgrade.md` step 7, `CHANGELOG.md` Unreleased and the `plan-and-apply` spec delta; done when Prettier and OpenSpec validation pass.

## 2. Verification

- [ ] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
