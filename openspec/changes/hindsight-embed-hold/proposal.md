## Why

On 2026-12-23 the owner chose all 23 actions of upgrade plan `181a4918` (uv `hindsight-embed`
1.3.3 -> 1.4.0 with `hindsight-api` and `hindsight-api-slim` 1.3.3 -> 1.4.0 among them). The
catalog marks `hindsight-embed` with `hold = "pinned on the owner's decision; moves only when the
owner asks, with hindsight-api"`, so `toolchain apply` refused the whole plan at the `hold` gate
(`uv:hindsight-embed: pinned on the owner's decision; moves only when the owner asks, with
hindsight-api`). The owner has asked; the hold is the catalog's record of that decision and has to
be lifted before the plan can run.

## What Changes

- `catalog/tools.toml`: the `hindsight-embed` entry drops its `hold`; `spec = "==1.3.3"`,
  `with = ["hindsight-api==1.3.3"]` and `moves_with = ["hindsight-api"]` stay as they are.
- No engine code, spec behavior or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After the owner-confirmed plan runs, a follow-up Change records
`hindsight-embed` 1.4.0 and `hindsight-api==1.4.0` and restores the hold.
