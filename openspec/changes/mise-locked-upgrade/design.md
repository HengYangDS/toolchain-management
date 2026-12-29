# Design

## Context

`mise use --global <tool>@latest` resolves from the global lockfile when it holds an entry for
the tool: the receipt's run log shows `mise use --global github:HengYangDS/architecture-publisher@latest`
installing 0.30.0, the locked version, exit 0. On this host `mise lock --global <tool>@<version>`
then `mise use --global <tool>@<version>` moved the tool (manual fix, 2026-12-29). `mise use
--help` states it: "Write `@latest` to install the newest release; in locked mode the lockfile
still decides."

## Goals / Non-Goals

- Goal: the mise plan's commands move both the lockfile entry and the installed tool, in an
  upgrade and in a rollback, so apply's verification passes.
- Non-goal: deciding the lockfile's platforms or checksums; `mise lock --global` does that.

## Decisions

- The lockfile is the one beside the global config that `mise.global_config` names, `mise.lock`.
  It exists on this host; a host without it and without locked mode keeps the single `use`.
- Locked mode is read as `mise -C <home> settings get locked` from the home directory, so a
  project's `locked = true` does not count for a global tool; a failed read counts as off, as
  `excludes` does.
- The lock command carries the same spec as the use (`@latest` or an exact version), which
  `mise lock --global --dry-run` accepted on this host for both forms.

## Risks / Trade-offs

- On a host where the global lockfile exists but locks other tools only, the extra `mise lock
--global <tool>@<version>` is a no-op for the others and locks the target; the tool is then
  installed at that version as the plan said.
- `mise lock` reaches the network to fetch release metadata; apply already runs the install.

## Review

No independent review is required: the Change edits one builder and its two callers, with tests.
