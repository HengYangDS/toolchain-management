## Why

On 2026-12-24 the owner-confirmed plan `df162648` landed on this host: `uv:arize-phoenix`
23.2.0 -> 23.3.0 (receipt `20261224T055721Z-df162648`), `uv:graphifyy` 0.9.132 -> 0.9.133, and
`npm:rust-anything` 6.3.0 -> 6.4.0. The owner asked for these three upgrades although they were
still inside the 24-hour release age, and the command environment waived the age for that batch
only. Upgrading a uv tool does not change the catalog, so `toolchain reconcile` reports these two
entries differing until the catalog names the installed versions. The npm entry declares no
version and already agrees.

## What Changes

- `catalog/tools.toml`: the `arize-phoenix` `spec` becomes `==23.3.0`; the `graphifyy` `spec`
  becomes `==0.9.133`, keeping its `extras`.
- No engine code, specification or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
