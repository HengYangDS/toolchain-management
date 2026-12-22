## Why

The owner-confirmed plan `7d6ffefa` upgraded `uv:cisco-ai-skill-scanner` 2.3.3 -> 2.3.4 on
2026-12-22 (published 2026-12-21 15:49 CST, past the 24 h release age; receipt
`20261222T082511Z-7d6ffefa`). The catalog declares `spec = "==2.3.3"` and the receipt now reads
`cisco-ai-skill-scanner==2.3.4`, so `toolchain reconcile` reports the uv channel differing.

## What Changes

- `catalog/tools.toml`: `cisco-ai-skill-scanner` `spec` becomes `==2.3.4`, matching its receipt.
- No engine code, spec behavior or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
