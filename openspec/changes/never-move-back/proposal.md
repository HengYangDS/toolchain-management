## Why

On 2026-12-23, after the owner had six npm globals upgraded inside the release age, the census listed
their previous versions as newer, such as `hyperframes 0.10.63 -> 0.10.60`, and `toolchain plan upgrade
npm:hyperframes` planned that downgrade. npm filters by its own `min-release-age`, so its "latest" can
be older than what is installed. The upgrade guide says nothing is moved back.

No channel compared versions; each only asked whether they differ. The uv planner judged it from the
upload time of the installed version, and two independent reviews found ways around that: a yanked or
pre-release installed version could be planned back.

## What Changes

- One function tells whether a target is an older release. The npm, uv, pnpm, mise and Go planners hold
  such a target.
- The uv planner no longer reads the upload time of the installed version. A tool whose installed
  release was withdrawn from PyPI can move forward again.
- The npm census asks npm without its age filter, as the uv census does, so it lists the newest release
  with its age.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `plan-and-apply`: no upgrade moves a version back, and what holds a uv tool.
- `toolchain-command`: npm's own age setting hides no newer version from the census.

## Impact

`channels/__init__.py`, `channels/npm.py`, `plan_upgrade.py`, their tests and the changelog.
