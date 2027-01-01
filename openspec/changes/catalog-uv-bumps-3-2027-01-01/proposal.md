# Proposal: Catalog the uv tools moved on 2027-01-01

## Why

On 2027-01-01 the owner said 「同意 apply」 to the upgrade plan with digest
`1354aa8e890d82457bdf968618c0a7fcaef094f0ed49cf9d04aeac17ccfa0fac`, and the toolchain applied it
(receipt `20270101T004955Z-1354aa8e`). The apply moved `diff-cover` and `graphifyy` and recorded a
catalog follow-up for each: `catalog/tools.toml` still declares the exact pins `==12.1.1` and
`==0.9.138`, so `toolchain reconcile` reports the uv channel differing.

## What Changes

- `catalog/tools.toml`: the uv entry for `diff-cover` moves from `==12.1.1` to `==12.1.2`.
- `catalog/tools.toml`: the uv entry for `graphifyy` moves from `==0.9.138` to `==0.9.139`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
