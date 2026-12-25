## Why

On 2026-12-26 the owner-confirmed plan `6a659774` moved `uv:openevolve` 0.4.1 -> 0.4.2
(receipt `20261225T210905Z-6a659774`). The catalog still names the previous version with its
exact pin `==0.4.1`, so `toolchain reconcile` reports the uv channel differing. The apply
receipt names the follow-up: `set uv:openevolve spec = '==0.4.2', with = [] in
catalog/tools.toml`.

## What Changes

- `catalog/tools.toml`: the `openevolve` `spec` becomes `==0.4.2`.
- No engine code, specification or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
