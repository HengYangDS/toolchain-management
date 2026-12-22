## Why

The owner-confirmed upgrades landed on this host on 2026-12-22: `uv:playwright` 1.66.0 -> 1.66.1
(receipt `playwright==1.66.1`) and `uv:hindsight-embed` 1.3.2 -> 1.3.3 with its `moves_with`
package `hindsight-api` 1.3.2 -> 1.3.3 (receipt `hindsight-embed==1.3.3`,
`hindsight-api==1.3.3`; receipt `20261222T030828Z-a9c5dff5`). Upgrading a pinned uv tool does not
change the catalog, so `toolchain reconcile` reports both entries differing until the catalog
names the installed versions.

## What Changes

- `catalog/tools.toml`: `playwright` `spec` becomes `==1.66.1`; `hindsight-embed` `spec` becomes
  `==1.3.3`, its `with` becomes `["hindsight-api==1.3.3"]`, and its `hold` is restored with the
  same reason it carried before the owner's asked upgrade.
- No engine code, spec behavior or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
