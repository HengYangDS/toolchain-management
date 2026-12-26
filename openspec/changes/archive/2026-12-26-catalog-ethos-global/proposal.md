## Why

On 2026-12-26 the owner had `github:HengYangDS/ethos@0.3.0-beta.1` installed as the global mise
tool (`mise use -g`, `~/.config/mise/config.toml`). The catalog's `mise` list names only
`github:HengYangDS/architecture-publisher` and `npm`, so `toolchain reconcile` now reports the
mise channel differing: `installed, not declared: github:HengYangDS/ethos`.

## What Changes

- `catalog/tools.toml`: the `mise` list gains
  `{ name = "github:HengYangDS/ethos", version = "0.3.0-beta.1" }`.
- No engine code, specification or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
