# Design

## Context

On this host `~/.config/mise/config.toml` holds each global tool's request and
`~/.config/mise/mise.lock` holds each locked version with `specifiers` naming the request it was
resolved for. Observations from 2026-12-29 on the real host:

- Request `latest`, lock entry `specifiers = ["latest"]` at 0.30.0: `mise use --global <tool>@latest`
  installed the locked 0.30.0 (receipt `60f777e8`); `mise lock --global <tool>@latest` then `mise
use --global <tool>@latest` moved both to 0.31.1.
- Request `0.30.0`, lock entry `specifiers = ["0.30.0"]`: `mise use --global <tool>@latest` alone
  moved the config request, the lock entry (`specifiers = ["latest"]`) and the install to 0.31.1;
  `mise lock --global <tool>@latest` first wrote version 0.31.1 with `specifiers = ["0.30.0"]`,
  and the following `mise use --global <tool>@latest` failed with `not in the lockfile`.
- Request `0.30.0`, target exact `0.31.1`: `mise use --global <tool>@0.31.1` alone moved all three.

The lock entry decides a use only when its `specifiers` match the request string, which is the
config's request; so a lock first only helps when the plan asks for that same request.

## Goals / Non-Goals

- Goal: the plan's commands succeed in every request/target pair the planner can emit, in upgrades
  and rollbacks, and still move the lock and the install together.
- Non-goal: changing the lockfile format or the planner's choice of the request (`want`).

## Decisions

- `upgrade_commands(name, version, requested, config, run)` adds `mise lock --global` only when
  `requested == version` and the global lockfile exists or locked mode is on.
- `requested` is the `requested_version` of the tool's row in `mise -C / ls --global --json`, the
  same reading the planner and rollback already use.
- Rollback passes the current row's `requested_version`; when the saved request equals the version
  the rollback asks for, the lock moves first as before.

## Risks / Trade-offs

- When the request differs from the target and locked mode is on without a lockfile entry for the
  new request, the `use` alone is what mise offers; the host's own sequence is the set above.

## Review

No independent review is required: the Change edits one condition in one builder, with tests.
