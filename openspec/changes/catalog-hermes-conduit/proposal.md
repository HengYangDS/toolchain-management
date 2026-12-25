## Why

On 2026-12-25 at 11:53 the owner installed the Homebrew cask `hermes-conduit` 1.2.5 (`brew
install hermes-conduit`, read from the shell history at 14:02) and then said 「放」 when asked
whether to add it to the catalog. `toolchain reconcile` reports the cask channel as "installed,
not declared: hermes-conduit" until the catalog names it.

## What Changes

- `catalog/tools.toml`: the cask list gains `hermes-conduit`, with the description Homebrew's own
  cask record carries.
- No engine code, specification or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
