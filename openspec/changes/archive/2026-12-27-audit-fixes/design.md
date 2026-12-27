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
- npm also refuses an exact version inside its own `min-release-age` at install time
  (`ETARGET`, checked on 2026-12-27 with npm 12.2.3: the same command with
  `npm_config_min_release_age_exclude=hyperframes` installed). An npm action therefore carries
  `env`, set by `npm.install_env(name)` to `{"npm_config_min_release_age_exclude": name}`, and
  apply merges an action's `env` over `gates.ACTION_ENV`. Only the approved target skips npm's
  age; its dependencies keep it.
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

- `_upgrade` reads `brew outdated` once before the kind loop whenever a formula or cask target
  is wanted, so a plan that names only a formula target still reads it once; the only change
  beyond the call count is none.
- A receiving reader of `plan upgrade --json` sees npm actions for young releases that it did
  not see before; the age gate still refuses them at apply as for other channels.

## Review

One reviewer who had not seen the Change read commit fe3a4a5 on 2026-12-27 and reported seven
findings. Answered in the second commit: the npm install environment above; the young npm plan
test now uses a young publish time and checks the advisory input and the gate; tests were added
for the rollback receipt read, the four other JSON readers and the CLI exit 2 path; the base
spec's two npm scenarios are modified with the delta; `mas.records` names its subcommand; the
rollback planner drops the unreachable cask branch; and the design risk, changelog and guide
wording are narrowed to what the code does.
