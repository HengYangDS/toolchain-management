# Proposal: Catalog the uv tools moved on 2026-12-31

## Why

On 2026-12-31 the owner said 「同意」 to the upgrade plan for `uv:arize-phoenix` and `uv:inspect-ai`
and the toolchain applied it (receipt `20261231T000537Z-7c231634`). `toolchain apply` moved both
uv tools and recorded a catalog follow-up for each: the catalog's uv entries still declare the
exact pins `==23.4.0` and `==0.3.298`, so `toolchain reconcile` reports the uv channel differing.

## What Changes

- `catalog/tools.toml`: the uv entry for `arize-phoenix` moves from `==23.4.0` to `==23.5.0`.
- `catalog/tools.toml`: the uv entry for `inspect-ai` moves from `==0.3.298` to `==0.3.299`.
- No engine code, specification or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
