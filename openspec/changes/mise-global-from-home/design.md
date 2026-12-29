# Design

## Context

`toolchain` runs a plan's commands as the caller's process does, in the caller's directory. On
2026-12-29 a plan applied from `~/projects/toolchain-management`, whose `.config/mise/config.toml`
has `locked = true`, ran `mise use --global github:HengYangDS/architecture-publisher@latest` and
mise refused it with `not in the lockfile`; the global lockfile's entry for the tool carried
`specifiers = ["0.30.0"]`. Run from `~` (`env -C ~`), the same command exited 0 and moved the
config request to `latest`, the lock entry to 0.31.1 with `specifiers = ["latest"]` and the
install to 0.31.1.

The channel already reads the global listing with `mise -C / ls --global --json` and the global
config with `mise -C <home> config ls --json` "from the home directory to skip project files".
The state-changing global commands did not do the same.

## Goals / Non-Goals

- Goal: a mise global upgrade or rollback command is unaffected by the caller's directory config,
  such as a repository's `locked = true`, in either the lock-then-use or the use-alone branch.
- Non-goal: changing the lockfile's contents or the planner's choice of request.

## Decisions

- `use_command` and the `mise lock` command use `mise -C <home>`, the form `global_config` uses.
- Reads that do not change the host (`mise latest`, `mise ls -g`, settings) are unchanged.

## Risks / Trade-offs

- A home directory with its own mise project config would still be read; on this host none exists
  beyond the global config.

## Review

No independent review is required: the Change adds a directory flag to two commands, with tests.
