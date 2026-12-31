# Proposal: Catalog the uv tools moved on 2026-12-31 (second batch)

## Why

On 2026-12-31 the owner said 「这几项升级现在都用 --ack age 升了吧」 and the toolchain applied the
waiting upgrades (receipt `20261231T071936Z-8ac2865c`). `toolchain apply` moved two uv tools and
recorded a catalog follow-up for each: the catalog's uv entries still declare the exact pins
`==12.1.0` and `==0.9.137`, so `toolchain reconcile` reports the uv channel differing.

## What Changes

- `catalog/tools.toml`: the uv entry for `diff-cover` moves from `==12.1.0` to `==12.1.1`.
- `catalog/tools.toml`: the uv entry for `graphifyy` moves from `==0.9.137` to `==0.9.138`.
- No engine code, specification or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
