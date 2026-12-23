## Why

On 2026-12-23 the census and the plan listed no newer version of `arize-phoenix` and `semble`,
although PyPI had 23.2.0 since 2026-12-19 and 0.9.2 since 2026-12-15. `uv tool list --outdated`
applies each tool's own receipt cutoff, and both receipts hold `exclude-newer =
"2026-12-13T11:40:07Z"`, so uv never reports a later release for them.

## What Changes

- The census and the plan ask uv for outdated tools with `UV_EXCLUDE_NEWER=0h`, so no receipt's
  cutoff hides a release. The census then judges the age, and the plan resolves under the release
  age as before.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `toolchain-command`: a uv receipt's cutoff does not hide a newer version.

## Impact

`channels/uv.py`, its tests and the changelog. A plan without a target can name more held uv tools,
because uv now reports releases younger than the release age.
