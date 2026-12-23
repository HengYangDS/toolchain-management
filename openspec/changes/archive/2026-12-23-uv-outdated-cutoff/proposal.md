## Why

On 2026-12-23 the census and the plan listed no newer version of `arize-phoenix` and `semble`,
although PyPI had 23.2.0 since 2026-12-19 and 0.9.2 since 2026-12-15. `uv tool list --outdated`
applies each tool's own receipt cutoff, and both receipts hold `exclude-newer =
"2026-12-13T11:40:07Z"`, so uv never reports a later release for them.

## What Changes

- The census asks uv for outdated tools with `UV_EXCLUDE_NEWER=0h` and judges the age of what it
  lists. The plan asks with the release age, which also replaces the receipt's cutoff.
- A held tool's reason mentions named packages only when the request names one, which `plan-scope`
  got wrong.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `toolchain-command`: a uv receipt's cutoff does not hide a newer version.

## Impact

`channels/uv.py`, `plan_upgrade.py`, their tests, the upgrade guide and the changelog. The census shows
only a tool's newest release, so a tool with a ready version and a younger one above it is shown as
too young; the plan still moves it to the ready one.
