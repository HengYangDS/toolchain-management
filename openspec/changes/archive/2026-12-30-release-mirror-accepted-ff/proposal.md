# Declare the accepted_ff release mirror

## Why

`main` is the release branch and `dev` the accepted branch. In this repository local `main` still
stands at `697d2c6` (2026-12-19) while `dev` is at `81dff55`, 150 commits ahead. The other managed
repositories declare `[release] mirror = "accepted_ff"` in `.ethos/release.toml`, and their
closeouts fast-forward the release branch along with the accepted branch.

## What Changes

- `.ethos/release.toml`: a `[release]` table gains `mirror = "accepted_ff"`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. Configuration only; `skip_specs: true`.

## Impact

`.ethos/release.toml` only. No runtime code, tests or publication peers change.
