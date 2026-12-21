## Why

The Hindsight daily audit of 2026-12-21 (step 10) reports that `toolchain reconcile` finds 2 of
9 channels differing: the Homebrew formula `cosign` 3.1.7 and the npm global `rust-anything`
6.3.0 are installed on this host but not declared in `catalog/tools.toml`. The repository rule is
that the catalog changes through a Change of this repository when the host and the catalog differ;
the owner chose to declare both entries.

## What Changes

- `catalog/tools.toml` declares `cosign` in the Homebrew formula list, with the description
  `brew info` reports, at the position `brew bundle dump` prints it.
- `catalog/tools.toml` declares `rust-anything` in the npm global list, in name order.
- No engine code, spec behavior or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
