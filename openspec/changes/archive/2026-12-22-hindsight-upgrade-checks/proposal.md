## Why

On 2026-12-22 the `hindsight-embed` 1.3.3 upgrade reinstalled stock files and dropped the D-42
bound in `hindsight_api/engine/consolidation/consolidator.py` (the Hindsight daily audit found
the 1.3.2 hardened file `bb9296f1…` replaced by stock 1.3.3 `cbd86fb4…`, with no
`observation_count` bound in `_build_fact_response_model`). The guide's Hindsight after-upgrade
checklist named neither this bound nor its owner, and its C-33 check commands still pointed at
`~/projects/agentic-workstation-notes/hindsight-ext`, a directory that no longer exists; the
audit scripts now live in `~/projects/memory-ops/hindsight`.

## What Changes

- `docs/guides/upgrade.md`: the Hindsight checks name the D-42 bound, who re-applies it (the
  memory-ops session) and the check before and after an upgrade; the C-33 test and date-audit
  commands point at `~/projects/memory-ops/hindsight`.
- No engine code or command behavior changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The guide is a how-to; this Change sets `skip_specs: true`.

## Impact

Only `docs/guides/upgrade.md`.
