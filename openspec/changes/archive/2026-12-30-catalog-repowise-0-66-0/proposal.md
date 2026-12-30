# Proposal: Catalog the repowise uv tool at 0.66.0

## Why

On 2026-12-30 the owner said 「同意」 to the upgrade plan for `uv:repowise` and the toolchain moved
the uv tool `repowise[litellm]` from 0.65.0 to 0.66.0 (receipt `20261230T025531Z-d5d51d58`). The
apply recorded a catalog follow-up: the catalog's uv entry still declares the exact pin `==0.65.0`,
so `toolchain reconcile` reports the uv channel differing.

## What Changes

- `catalog/tools.toml`: the uv entry for `repowise` moves from `==0.65.0` to `==0.66.0`.
- No engine code, specification or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
