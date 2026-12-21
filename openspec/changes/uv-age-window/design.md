## Context

See proposal.md - Why. `_plan_uv` reads the newest version from `uv tool list --outdated` and
writes `name[extras]==<newest>` into `requirements.in` for `uv pip compile`, which is called
with `--exclude-newer <age>h` (the release age read from mise). For a release younger than that
window, uv has no candidate for the pin and exits with "No solution found", which `_plan_uv`
raises as a PlanError for the whole request.

## Goals / Non-Goals

- Goals: a uv plan picks its target under the same release-age window the compile applies; a
  release younger than the age waits for the next pass without failing the plan; an installed
  version is never moved back to satisfy the age.
- Non-Goals: changing the age source or value; changing the uv gates, the closure constraints,
  the install command or rollback; planning a uv target that is itself younger than the release
  age (the compile window does not allow one, as before).

## Decisions

- Write the tool's own requirement unpinned (`name[extras]`) into the compile input and take the
  version `uv pip compile` resolves as the action's target. uv then selects the newest version
  the window allows, the same choice `uv tool upgrade --exclude-newer <age>h` makes, so an
  earlier allowed release can land before the newest one reaches the age, and a newest version
  still inside the window resolves to the installed version.
- Keep the pinned `name[extras]==<target>` for the install command and the verify requirement,
  built after the resolve from the resolved target.
- Skip the tool when the resolved version equals the installed one (the release waits), and
  when the installed version's own PyPI upload time is within the age window: that is the only
  way the resolved version could be older than the installed one, and nothing already installed
  is moved back to satisfy the age.
- Keep `main_requirement(name, entry, target)` and let `target=None` leave the pin out, so the
  extras rule stays in one place.

## Risks / Trade-offs

- A uv tool whose newest version conflicts with its other requirements now resolves to an older
  allowed version instead of failing the compile; the plan names the resolved version and its
  publish time, so the target is visible before apply.
- The skip of a younger installed version reads the PyPI upload time as the sign of a younger
  release; a backport published later than a newer version would also skip that move until the
  installed version ages. Nothing is lost: the tool stays installed.
- Tests drive the compile through the existing fake runner; no package manager or network is
  called.

## Migration Plan

Fix `_plan_uv` and `main_requirement`, run `mise run check`, land the Change, reinstall the
`toolchain` uv tool, then run `toolchain plan upgrade` with no target on the host and confirm it
plans without the `cisco-ai-skill-scanner` failure.
