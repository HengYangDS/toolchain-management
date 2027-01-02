# Proposal: Catalog the diff-cover uv tool at 12.1.3

## Why

On 2027-01-02 the owner said 「出计划并走 catalog Change 吧」 to the upgrade plan for `uv:diff-cover`
and the toolchain moved the uv tool from 12.1.2 to 12.1.3 (receipt `20270102T024105Z-74b38e30`). The
apply recorded a catalog follow-up: the catalog's uv entry still declares the exact pin `==12.1.2`,
so `toolchain reconcile` reports the uv channel differing.

## What Changes

- `catalog/tools.toml`: the uv entry for `diff-cover` moves from `==12.1.2` to `==12.1.3`.
- No engine code, specification or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
