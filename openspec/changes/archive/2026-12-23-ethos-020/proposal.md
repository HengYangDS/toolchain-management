## Why

ETHOS published the stable release `v0.2.0` on 2026-12-23 (not a prerelease; it upgrades from
`0.2.0-beta.18`, `0.2.0-beta.16` and `0.2.0-beta.15`). This repository pins `github:HengYangDS/ethos`
at `0.2.0-beta.18` in `.config/mise/config.toml`, with the matching `.config/mise/mise.lock` from
the `screen-surface` Change. The owner asked on 2026-12-23 to move the pin to `0.2.0`.

## What Changes

- `.config/mise/config.toml`: `"github:HengYangDS/ethos" = "0.2.0"`.
- `.config/mise/mise.lock`: regenerated for `0.2.0` (three platforms, the v0.2.0 assets).
- The repository's selected ETHOS runtime (`.git/ethos/runtime/CURRENT`, not tracked) moves to the
  `0.2.0` host installation with `ethos hook install --runtime`.
- No engine code or catalog change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The pin lives in mise configuration, not in a specification, so this Change sets
`skip_specs: true`.

## Impact

`.config/mise/config.toml` and `.config/mise/mise.lock`. After it lands, `ethos --version` in this
repository reports `0.2.0`, `ethos status` passes and `toolchain reconcile` reports all 9 channels
agreeing.
