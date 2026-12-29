# Proposal: Run a mise global command from the home directory

## Why

On 2026-12-29 receipt `20261229T082244Z-0e8d2adc` applied the edge-fix plan for
`github:HengYangDS/architecture-publisher` from the toolchain repository and failed: the plan
ran `mise use --global github:HengYangDS/architecture-publisher@latest` alone, because the
global config's request (`0.30.0`) differed from the version asked for (`latest`). The command
ran in the repository directory, whose `.config/mise/config.toml` sets `locked = true`, so mise
refused it with `not in the lockfile`. The same command run from the home directory moved the
request, the lock entry (`specifiers = ["latest"]`) and the install to 0.31.1, exit 0. A
project's `locked = true` therefore applies to `mise use --global` through the caller's
directory.

## What Changes

- `src/toolchain_management/channels/mise.py`: the mise global `use` and `lock` commands run
  with `mise -C <home>`, so the caller's directory config does not apply to a global tool; the
  channel's other global reads already name `/` or the home directory the same way.
- Tests, `docs/guides/upgrade.md` step 7, `CHANGELOG.md` and the `plan-and-apply` spec record
  the home-directory form of the commands.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `plan-and-apply`: a mise global upgrade or rollback runs its `mise lock --global` and `mise
use --global` from the home directory.

## Impact

`channels/mise.py`, its tests, `docs/guides/upgrade.md` and `CHANGELOG.md`. Apply verification,
the config/state checks and the lockfile's contents are unchanged.
