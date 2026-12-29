# Proposal: Catalog the graphifyy uv tool at 0.9.136

## Why

On 2026-12-29 the owner said 「现在用 --ack age 跳过等待，能升的都升」 and the toolchain applied the
waiting upgrades across the channels. `toolchain apply` moved the uv tool `graphifyy` from 0.9.133
to 0.9.136 and recorded a catalog follow-up: the catalog's uv entry still declares the exact pin
`==0.9.133`, so `toolchain reconcile` reports the uv channel differing.

## What Changes

- `catalog/tools.toml`: the uv entry for `graphifyy` moves from `==0.9.133` to `==0.9.136`.
- No engine code, specification or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
