## Why

On 2026-12-23 the first real App Store upgrade through `toolchain apply` (WPS Office 12.1.30313 to
12.1.30324, receipt `20261223T021239Z-5ef10202`) completed, but verify read no version and recorded
`verify_failed`. The batch stopped before its last 14 actions, and the owner had to confirm another
plan. The mas list gave no version for the app just after its bundle was replaced; a later read
showed 12.1.30324 in the list and in the bundle. mas finds apps through Spotlight, so the likely
cause is that the new bundle was not indexed yet.

The same receipt gives the end of each command as its `started_at`.

## What Changes

- Verify of a mas action reads `CFBundleShortVersionString` from the `Info.plist` of the app bundle
  the plan recorded, instead of the mas list.
- A mas plan is refused when mas names no path for an outdated app.
- A receipt's `started_at` for a command is read before the command runs.
- Any error while verifying an action, on every channel, is a failed verification.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `plan-and-apply`: the source of a mas action's verified version, and the refusal of an app
  without a path.

## Impact

`channels/mas.py`, `plan_mas.py` and `apply.py`, their tests, DR-0009, the upgrade guide and the
changelog. A stored mas plan from before this Change is stale, because its actions differ.
