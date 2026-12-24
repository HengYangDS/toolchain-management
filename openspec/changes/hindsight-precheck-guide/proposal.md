## Why

The guide's Hindsight bullets say what to check after an upgrade installs stock files and drops
the D-42 bound, but nothing before one: on 2026-12-22 and again on 2026-12-23 an upgrade of
`hindsight-embed` replaced the bounded `consolidator.py` with the stock file, and the memory-ops
session, which owns Hindsight, re-applied the bound afterwards each time. The owner asked on
2026-12-24 that the guide say to read D-42 before such an upgrade, so the planning step names the
bound, its owner and the rollback copies instead of leaving that to be discovered afterwards.

## What Changes

- `docs/guides/upgrade.md`: the uv step of Order says that before a batch that moves
  `uv:hindsight-embed` the session reads D-42 and its record, agrees with the memory-ops session
  that it re-applies the bound and restarts the API after the apply, and treats the batch as
  unfinished until the check in the after-batch section passes.
- No engine code or command behavior changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The guide is a how-to; this Change sets `skip_specs: true`.

## Impact

Only `docs/guides/upgrade.md`.
