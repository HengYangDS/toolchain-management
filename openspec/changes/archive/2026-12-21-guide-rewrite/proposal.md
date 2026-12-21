## Why

This is the last Change of phase 3. `docs/guides/upgrade.md` is the host's only manual for an
upgrade pass, and its knowledge (who upgrades, preflight, the release age, pins and holds,
steps that have bitten, the checks, the rollback table, what is not verified) stays valid. Its
wording about the product is behind, though: the intro names fewer channels than `toolchain
plan` and `apply` cover, the order's uv, npm and mise steps still give only by-hand commands,
the age table has no row for Go tools or App Store apps, the rollback table gives only by-hand
commands for uv, npm and mise and no App Store row, and the not-verified list leaves out Go
tools and App Store apps. The phase 3 design (D8) sets this Change's job: each channel section
names the product command that now does the work.

## What Changes

- `docs/guides/upgrade.md`: the intro, the "What is outdated" opening, the age table, the
  "Order" steps for uv tools, npm globals and mise global tools, a note on taps, the
  "Rollback" rows for uv tools, npm globals and mise global tools and an App Store row, and
  "Not verified" are rewritten to match what the product does today.
- The "Who upgrades" section names the session that owns Homebrew today (工具链管理), keeping
  the owner's 2026-11-26 word as quoted history.
- No engine code or command behavior changes; no other document changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The guide is a how-to, not a capability; this Change sets `skip_specs: true`.

## Impact

Only `docs/guides/upgrade.md`.
