# Proposal: Catalog the uv tools moved on 2026-12-30

## Why

On 2026-12-30 the owner said 「现在都升了吧」 and the toolchain applied the waiting upgrades
(receipt `20261230T051409Z-88011391`). `toolchain apply` moved three uv tools and recorded a
catalog follow-up for each: the catalog's uv entries still declare the exact pins `==23.3.0`,
`==12.0.0` and `==0.9.136`, so `toolchain reconcile` reports the uv channel differing.

## What Changes

- `catalog/tools.toml`: the uv entry for `arize-phoenix` moves from `==23.3.0` to `==23.4.0`.
- `catalog/tools.toml`: the uv entry for `diff-cover` moves from `==12.0.0` to `==12.1.0`.
- `catalog/tools.toml`: the uv entry for `graphifyy` moves from `==0.9.136` to `==0.9.137`.
- No engine code, specification or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
