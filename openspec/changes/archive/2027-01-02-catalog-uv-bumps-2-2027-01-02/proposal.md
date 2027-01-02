# Proposal: Catalog the graphifyy uv tool at 0.9.140

## Why

On 2027-01-02 the owner said 「突破 24 小时限制，本次能升的都升」 to the upgrade of `uv:graphifyy`
and the toolchain moved the uv tool from 0.9.139 to 0.9.140 (receipt `20270102T035817Z-e52658c8`).
The apply recorded a catalog follow-up: the catalog's uv entry still declares the exact pin
`==0.9.139`, so `toolchain reconcile` reports the uv channel differing.

## What Changes

- `catalog/tools.toml`: the uv entry for `graphifyy` moves from `==0.9.139` to `==0.9.140`.
- No engine code, specification or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
