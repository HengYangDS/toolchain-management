## Context

See proposal.md - Why. `_plan_uv` in `plan_upgrade.py` skips an action when the installed
version's upload time is within the window (`_age_ok(...) is False`), which lets an unread time
(`None`) through. The compile runs once; when the release-age window holds the tool at its
installed version the loop continues and drops any `--package` request. The catalog follow-up
hard-codes `==<target>`, which matches the moved path's main requirement but not the receipt's
own requirement in the package-only path. The carried-package loop silently skips packages the
compile output does not name as `name==`.

## Goals / Non-Goals

- Goals: close the five review findings with the smallest change in the existing helpers; add a
  regression test for each.
- Non-Goals: comparing versions lexically; adding a runtime dependency; changing the moved
  path's `==<target>` follow-up; `moves_with` moving packages while the tool itself stays.

## Decisions

- Hold the tool unless `_age_ok(installed_published, ...) is True`: an unread upload time is as
  unsafe as a young installed version, and the repo has no runtime version comparator.
- When the compile resolves the tool to its installed version and `--package`s were named,
  reset the requirement texts to the receipt's own and compile again with only the named
  packages moving; the loop breaks after the second pass. `moves_with` packages move only with
  the tool.
- `uv.catalog_followup` takes the specifier by stripping the normalized name and optional
  `[extras]` from the main requirement text; the follow-up carries null when there is none and
  `apply.report` prints `none` for it.
- A carried package whose compile line is not `name==<version>` raises `PlanError` with the
  same wording as the tool's own check.

## Risks / Trade-offs

- A tool whose installed version's upload time cannot be read never moves by plan; the operator
  sees no action for it. Re-running the plan once PyPI answers resolves it.
- The second compile runs only when the first resolves the tool to the installed version and
  `--package`s were named.

## Migration Plan

Run `mise run check`, land the Change, reinstall the `toolchain` uv tool.
