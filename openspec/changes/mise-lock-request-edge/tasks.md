## 1. Run the use alone when the request differs

- [ ] 1.1 In `channels/mise.py`, make `upgrade_commands` take the current request and add `mise lock --global` only when the request equals the version asked for; pass it from `plan_upgrade._plan_mise` and `plan_rollback._mise_rollback`; done when tests cover a differing request (single use) and a matching request (lock then use) for upgrade and rollback.
- [ ] 1.2 Update `docs/guides/upgrade.md` step 7, `CHANGELOG.md` Unreleased and the `plan-and-apply` spec delta; done when Prettier and OpenSpec validation pass.

## 2. Verification

- [ ] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
