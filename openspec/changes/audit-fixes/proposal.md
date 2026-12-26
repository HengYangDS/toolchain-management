## Why

A read-only audit of the whole repository on 2026-12-27 found eight defects and small
redundancies: the npm planner let npm's own `min-release-age` filter out young releases that
the census lists, so the advisory, exemption and acknowledgement paths of the age gate could
not be reached for npm; a package manager print that is not JSON or TOML made `plan` and
`apply` crash with a traceback instead of a command error; a default plan ran `brew outdated`
twice; and five small redundancies or silent fallbacks sat in reporting, the proof-bound gate,
the mise channel, the rollback channel list and the uv receipt lookup.

## What Changes

- `toolchain plan upgrade` asks npm for outdated globals with `min-release-age` set to 0, the
  same way the census does, and leaves the age to the age gate. The npm entry leaves the
  "nothing newer" note's list of channels that may hide a young release.
- The JSON and TOML readers of npm, mise, pnpm, mas, uv receipts and the uv rollback raise a
  command error naming the command instead of letting a decode error escape.
- A Homebrew plan reads `brew outdated --json=v2` once for both formulae and casks.
- The plan report drops a redundant condition; the proof-bound gate keeps only the tool keys;
  the mise channel keeps one name for its global listing; the channels that offer no rollback
  come from one table shared by the rollback planner and the apply report; a uv receipt without
  the tool's own requirement is refused instead of editing its first requirement.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `plan-and-apply`: the npm plan is no longer limited by npm's own release age, and unreadable
  package-manager output is a command error.

## Impact

`src/toolchain_management/plan_upgrade.py`, `plan_homebrew.py`, `plan_rollback.py`, `plan.py`,
`apply.py`, `gates.py`, `process.py`, `channels/npm.py`, `channels/mise.py`, `channels/pnpm.py`,
`channels/mas.py`, their tests, `docs/guides/upgrade.md` and `CHANGELOG.md`.
