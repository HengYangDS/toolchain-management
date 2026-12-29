# Proposal: Run the mise use alone when the request differs from the target

## Why

The Change `mise-locked-upgrade` made a locked mise global upgrade run `mise lock --global
<tool>@<version>` before `mise use --global <tool>@<version>`. A real host run on 2026-12-29
(`receipt 20261229T060526Z-47d8583f`) showed that this fails when the global config's request for
the tool differs from the version the plan asks for: with the config asking `0.30.0` and the plan
asking `latest`, `mise lock --global <tool>@latest` wrote version 0.31.1 with `specifiers =
["0.30.0"]` (the config's request), and `mise use --global <tool>@latest` then failed with
`not in the lockfile`. `mise use --global <tool>@latest` alone moved the tool, the config request
and the lockfile to 0.31.1 in the same host (manual check the same day).

## What Changes

- `src/toolchain_management/channels/mise.py`: the command builder takes the request the global
  config now holds; only when that request equals the version asked for, and the global lockfile
  exists or locked mode is on, do the commands start with `mise lock --global`; otherwise they are
  the `mise use` alone.
- `plan_upgrade._plan_mise` and `plan_rollback._mise_rollback` pass the current request.
- Tests, `docs/guides/upgrade.md` step 7, `CHANGELOG.md` and the `plan-and-apply` spec record the
  condition.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `plan-and-apply`: a locked mise global moves its lockfile first only when the global config
  already requests the version the plan asks for; when the request differs, the plan runs the
  `mise use` alone.

## Impact

`channels/mise.py`, `plan_upgrade.py`, `plan_rollback.py`, their tests, `docs/guides/upgrade.md`
and `CHANGELOG.md`. Apply verification, the config/state checks and the lockfile's contents are
unchanged.
