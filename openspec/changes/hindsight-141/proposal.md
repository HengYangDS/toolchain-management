## Why

Hindsight 1.4.0, installed here on 2026-12-23, fails every hourly maintenance run (upstream issue
#7781), so expired sessions are not removed. 1.4.1 fixes it. The catalog holds `hindsight-embed`
until the owner asks; the owner asked on 2026-12-23 and also asked for every tool that has a newer
stable version to be upgraded now, without the 24-hour release age for this batch.

## What Changes

- `catalog/tools.toml`: the uv entries take the versions the batch installs. `hindsight-embed` keeps
  its hold. The hold is lifted in this Change's working tree only while the confirmed plan runs.
- `catalog/policy.toml`: a check fails when an upgrade of `hindsight-embed` replaces the locally
  patched `consolidator.py`. Two upgrades had dropped that patch in two days.
- No engine code, specification or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

`catalog/tools.toml` and `catalog/policy.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
