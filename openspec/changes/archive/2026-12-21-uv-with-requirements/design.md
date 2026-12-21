## Context

See proposal.md - Why. The plan applied on 2026-12-22 ran the two actions in order: `uv:playwright`
succeeded (`playwright 1.66.1, 2 pins match the plan`), `uv:hindsight-embed` failed before
changing anything (`uv tool install` exit 2 on the second positional package). The failed apply
left its receipt at `~/.local/state/toolchain-management/receipts/20261221T173107Z-12697b1c/`;
the product never rolls back by itself.

## Goals / Non-Goals

- Goals: an upgrade or rollback of a uv tool whose receipt holds `with` requirements runs the
  install command uv accepts; the tool's own package is always the positional one.
- Non-Goals: rolling back playwright in this Change; re-running the apply; changing what a
  receipt records.

## Decisions

- `requirement_args` turns the first requirement into the package and each further one into
  `--with <requirement>`. `upgrade_command` sorts the tool's own requirement first, and
  `replay_command` does the same when given the tool's name (the rollback planner passes it).
- Keep `--constraints`, `--overrides`, `--python` and the receipt's options as they were.

## Risks / Trade-offs

- A receipt whose first requirement is not the tool's own was replayed in the wrong order
  before; with `name` given, the tool's own requirement is moved first, and the remaining
  requirements keep their receipt order.
- The failed apply's receipt stays as recorded history; the next plan starts from the installed
  state (playwright 1.66.1, hindsight-embed 1.3.2).

## Migration Plan

Run `mise run check`, land the Change, reinstall the `toolchain` uv tool, plan
`uv:hindsight-embed`, confirm the digest with the owner, apply with `--ack in-use`, restart the
Hindsight service, then land the catalog follow-up.
