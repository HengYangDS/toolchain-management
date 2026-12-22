## Why

The owner-confirmed plan `37bb01dc` upgraded `uv:graphifyy` 0.9.131 -> 0.9.132 and
`npm:hyperframes` 0.10.49 -> 0.10.58 on 2026-12-22 (receipt `20261222T045702Z-37bb01dc`). The
upgrade pinned the tool's own requirement in the receipt (`graphifyy[mcp,sql]==0.9.132`), while
the catalog entry declared no `spec`, so `toolchain reconcile` reports the uv channel differing
on `graphifyy`. `npm:hyperframes` has no declared version and already agrees.

## What Changes

- `catalog/tools.toml`: `graphifyy` gains `spec = "==0.9.132"`, matching its receipt.
- No engine code, spec behavior or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
