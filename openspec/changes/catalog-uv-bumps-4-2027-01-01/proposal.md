# Proposal: Catalog the openevolve uv tool at 0.4.3

## Why

On 2027-01-01 the owner said 「同意」 to the upgrade plan for `uv:openevolve` and the toolchain
moved the uv tool from 0.4.2 to 0.4.3 (receipt `20270101T030920Z-ba3a823d`). The apply recorded a
catalog follow-up: the catalog's uv entry still declares the exact pin `==0.4.2`, so
`toolchain reconcile` reports the uv channel differing.

## What Changes

- `catalog/tools.toml`: the uv entry for `openevolve` moves from `==0.4.2` to `==0.4.3`.
- No engine code, specification or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
