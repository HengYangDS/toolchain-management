## Context

See proposal.md - Why. The command's output and exit codes are already the contract in the
`toolchain-command` capability; the missing piece is the profile declaration R-65 asks for, and
the pin must move to `0.2.0-beta.18` before the pinned ETHOS accepts that declaration.

## Goals / Non-Goals

- Goals: remove the `screen-output` and `structured-logging` gaps without changing any command
  output, on an ETHOS that validates the declaration.
- Non-Goals: a presentation module, a JSON envelope with `schema_version` and `outcome`, or a
  logger for diagnostics; those belong to a later format change if the owner asks for one.

## Decisions

- Declare `src/toolchain_management/cli.py` as the one screen module: every direct write to
  standard output or standard error in the package lives there; other modules return data.
  `cli.py` prints its JSON with `indent=1`, so it is not the compact JSON form the scan reports
  outside the declaration.
- Move the pin to `0.2.0-beta.18` in the same Change: `0.2.0-beta.15` rejects the `[screen]`
  section as `repository_profile_invalid`, so the declaration cannot land on its own.
- Alternative considered: route output through a new presentation module and render 2-space JSON
  with `schema_version` and `outcome`. Rejected for now because it changes the documented output
  contract, tests and docs for no behavior gain.

## Risks / Trade-offs

- A later module that writes to the screen must be added to `[screen].modules` -> the ETHOS
  scan reports it as a gap.
- A declared entry that matches no tracked path is itself reported as a gap -> keep the entry
  exact.

## Migration Plan

Bump the pin and regenerate the mise lock, edit `.ethos/profile.toml`, run `mise run check`,
and confirm `ethos status` reports no `repository_profile_invalid` and no screen gap.
