## Why

On 2026-12-23 the owner-confirmed plan `5ef10202` landed on this host: `uv:hindsight-embed`
1.3.3 -> 1.4.0 with its `moves_with` package `hindsight-api` 1.3.3 -> 1.4.0 (receipt
`20261223T021239Z-5ef10202`), `uv:mlx-audio` 0.6.12 -> 0.6.13 and `uv:mlx-vlm`
0.8.5 -> 0.8.6. Upgrading a uv tool does not change the catalog, so `toolchain reconcile`
reports these three entries differing until the catalog names the installed versions.

## What Changes

- `catalog/tools.toml`: `hindsight-embed` `spec` becomes `==1.4.0`, its `with` becomes
  `["hindsight-api==1.4.0"]`, and its `hold` is restored with the same reason it carried before
  the owner's asked upgrade; `mlx-audio` `spec` becomes `==0.6.13`; `mlx-vlm` `spec` becomes
  `==0.8.6`.
- No engine code, spec behavior or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
