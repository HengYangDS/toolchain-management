# Proposal: Move a locked mise global through its lockfile

## Why

On 2026-12-29 receipt `20261229T025011Z-60f777e8` upgraded the mise global tool
`github:HengYangDS/architecture-publisher` and verified `verify_failed`: the action ran
`mise use --global github:HengYangDS/architecture-publisher@latest`, the global lockfile
`~/.config/mise/mise.lock` held 0.30.0, and mise resolved `@latest` to the locked version,
installed 0.30.0 again and left 0.31.1 uninstalled. The lockfile decides a `@latest` request, so
the lock must move first: `mise lock --global <tool>@<version>`, then `mise use --global
<tool>@<version>`.

## What Changes

- `src/toolchain_management/channels/mise.py`: one builder gives the commands for a global tool;
  when the global lockfile exists beside the global config, or `mise -C <home> settings get
locked` is true, they are `mise lock --global <tool>@<version>` then `mise use --global
<tool>@<version>`; otherwise the `use` alone.
- `toolchain plan upgrade` and `toolchain plan rollback` use that builder for a mise global.
- `docs/guides/upgrade.md` step 7 and `CHANGELOG.md` record the two commands.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `plan-and-apply`: a mise global whose lockfile exists or locked mode is on moves the lockfile
  entry before `mise use`, in upgrades and rollbacks alike.

## Impact

`channels/mise.py`, `plan_upgrade.py`, `plan_rollback.py`, their tests, `docs/guides/upgrade.md`
and `CHANGELOG.md`. The apply verification and the action's config/state checks are unchanged.
