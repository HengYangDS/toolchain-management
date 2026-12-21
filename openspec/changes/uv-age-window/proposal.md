# Change: uv-age-window

## Why

`toolchain plan upgrade` with no target failed on 2026-12-21 19:48 CST (exit 2): `uv pip compile`
for `cisco-ai-skill-scanner` could not solve `cisco-ai-skill-scanner==2.3.4`. The planner pins
the tool's requirement to the newest version that `uv tool list --outdated` reports, while the
compile also passes `--exclude-newer 24h` (the release age); a version published within that
window is filtered out, so pinning to it makes the resolve unsatisfiable. Any uv tool whose newest
release is younger than the age breaks the whole no-target plan.

## What Changes

- `toolchain plan upgrade` resolves a uv tool it plans to move without pinning it to the index's
  newest version: the requirement written for `uv pip compile` keeps the tool's extras and drops
  the version, so uv picks the newest version the release-age window allows, and that resolved
  version is the action's target.
- When the resolved version is the installed one, the release waits for the next pass and the
  tool is skipped with no action instead of failing the plan. When the installed version was
  itself published within the release-age window, the tool is skipped too, so the plan never
  moves an installed version back to satisfy the age.
- The plan-and-apply spec says the target is the newest version the release-age window allows.
- Tests: a younger newest version resolves to the installed version and leaves the plan empty;
  an allowed version between the installed one and the newest is the target; a younger installed
  version is skipped; `main_requirement` without a target keeps extras and drops the pin.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `plan-and-apply`: a uv upgrade's target is the newest version the release-age window allows.

## Impact

- `src/toolchain_management/plan_upgrade.py`, `src/toolchain_management/channels/uv.py`,
  `openspec/changes/uv-age-window/specs/plan-and-apply/spec.md`, `tests/test_plan.py`,
  `tests/test_plan_helpers.py`, `docs/guides/upgrade.md`, `CHANGELOG.md`.
- After landing, the installed `toolchain` uv tool is reinstalled and `toolchain plan upgrade`
  with no target is run on the host.
