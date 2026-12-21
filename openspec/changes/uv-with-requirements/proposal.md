## Why

On 2026-12-22 the owner-confirmed plan `12697b1c` upgraded `uv:playwright` to 1.66.1 and then
failed on `uv:hindsight-embed`: its install command passed `hindsight-embed==1.3.3
hindsight-api==1.3.3` as two positional arguments, and `uv tool install` takes one PACKAGE
(`error: unexpected argument 'hindsight-api==1.3.3' found`, exit 2). The receipt holds
`hindsight-api` as a second requirement from the catalog's `with`; `uv` expects it as
`--with hindsight-api==1.3.3`. `replay_command` builds the same positional list, so a rollback
of any receipt with `with` packages would fail the same way.

## What Changes

- `uv.upgrade_command` and `uv.replay_command` pass the tool's own requirement as the single
  package argument and every further requirement with `--with`; the tool's own requirement
  comes first even when the receipt lists another first.
- `plan_rollback` passes the tool's name to `replay_command`.
- A plan-and-apply requirement and two scenarios.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `plan-and-apply`: a uv install names one package and passes extra requirements with `--with`.

## Impact

`src/toolchain_management/channels/uv.py`, `src/toolchain_management/plan_rollback.py`,
`tests/test_plan.py`, `tests/test_plan_helpers.py`, `CHANGELOG.md` and the plan-and-apply
specification.
