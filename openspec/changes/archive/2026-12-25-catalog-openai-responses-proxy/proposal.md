## Why

On 2026-12-25 the owner installed the Homebrew formula `openai-responses-proxy-rust` 0.2.0
from `hengyangds/tap` (Cellar time 19:33:59, `brew info` says "Installed (on request)") and
answered 「加上」 when asked whether to add it to the catalog. `toolchain reconcile` reports the
formula channel as "installed, not declared: openai-responses-proxy-rust" until the catalog names
it. Its sibling from the same tap, the cask `aigw`, is already declared.

## What Changes

- `catalog/tools.toml`: the formula list gains `openai-responses-proxy-rust`, with the description
  `brew info` carries.
- No engine code, specification or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The host-catalog specification says the catalog holds the host's declared software without
listing entries, so this Change sets `skip_specs: true`.

## Impact

Only `catalog/tools.toml`. After it lands, `toolchain reconcile` reports all 9 channels agreeing.
