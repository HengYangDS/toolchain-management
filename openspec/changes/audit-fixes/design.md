## Context

The audit of 2026-12-27 read the whole engine. The findings that change behaviour are the npm
release age (census passed `npm_config_min_release_age=0`, the planner did not, so the 06:39
plan on 2026-12-27 held no npm action while the census listed two young npm releases) and the
decode errors that escape the `ValueError` the CLI does not catch.

## Goals / Non-Goals

- Goal: one rule for the release age across channels; a failed decode names the command and
  exits 2; one `brew outdated` read per plan; the five small redundancies and the silent
  fallback removed.
- Non-goal: changing the age gate's advisory rule (design D6 of `plan-apply-rollback` records
  it as accepted), and changing any host software.

## Decisions

- `channels.npm.NO_AGE_ENV` holds `{"npm_config_min_release_age": "0"}`; the census and
  `_plan_npm` both pass it. The gate already refuses a young target unless it names an advisory,
  is exempt or the owner acknowledges it, as it does for Homebrew, pnpm and Go. `MAY_HIDE` drops
  its `npm` entry because the planner no longer hides a young release.
- `process.parse_json(text, what)` parses command output and raises `RuntimeError` naming the
  command when it is not JSON; npm outdated, mise `ls` and `config ls`, pnpm `ls` and mas use
  it. The two uv receipt reads (upgrade and rollback) catch `ValueError` and raise `PlanError`.
  The CLI's own `except` stays as it is.
- `_upgrade` reads `homebrew.outdated(env.run)` once when the request covers a formula or a
  cask, and passes the records to `_plan_homebrew` for each kind.
- `plan_rollback.NO_ROLLBACK` maps each channel that offers no rollback to its reason; the
  rollback planner raises from it and the apply report counts rollbackable actions as those
  not in it.
- `_plan_uv` refuses a receipt that holds no requirement with the tool's own name instead of
  taking the first requirement.

## Risks / Trade-offs

- A plan that covers Homebrew now lists a Homebrew action before the action's kind loop only
  when a formula or cask target is wanted; `brew outdated` is still read for a plan that names
  only a formula target. No behaviour change beyond the call count.
- A receiving reader of `plan upgrade --json` sees npm actions for young releases that it did
  not see before; the age gate still refuses them at apply as for other channels.

## Review

One reviewer who has not seen the Change reads the whole diff before the Change is archived.
