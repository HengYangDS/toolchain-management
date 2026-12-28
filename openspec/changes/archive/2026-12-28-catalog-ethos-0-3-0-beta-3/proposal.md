## Why

On 2026-12-28 the owner said 「确认执行」 for moving the global mise tool `github:HengYangDS/ethos`
from 0.3.0-beta.2 to 0.3.0-beta.3, after the ETHOS release session asked for the new release to
be installed on the host. `mise use -g github:HengYangDS/ethos@0.3.0-beta.3` wrote the global
config and `mise.lock`, so the catalog's `mise` list, which declared `0.3.0-beta.2`, no longer
matches the host.

## What Changes

- `catalog/tools.toml`: the `mise` entry for `github:HengYangDS/ethos` moves from `0.3.0-beta.2`
  to `0.3.0-beta.3`.
- No engine code, specification or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
