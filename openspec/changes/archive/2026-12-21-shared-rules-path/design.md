## Context

See proposal.md - Why. The notes session moved `rules/AGENTS.md` (including the ten host
admission rules) to the ETHOS-governed `~/projects/agent-rules/rules/`, and changed the three
agent entry points, the Hermes link and the notes queue scripts itself. It asked sessions whose
scripts or documents cite the old path to change them, historical record entries excepted.

## Goals / Non-Goals

- Goals: every live reference to the shared rules in this repository names the path that exists.
- Non-Goals: changing the notes repository's `libexec/` or `hindsight-ext/` paths, which did
  not move; editing dated handoff records under `~/projects/handoffs/`, which are history.

## Decisions

- Change the two live references found by searching the repository for `rules/AGENTS.md`:
  `AGENTS.md` line 5 and the Memory row of `docs/guides/upgrade.md`. Leave the three
  `agentic-workstation-notes/libexec/` and `hindsight-ext/` mentions in the guide as they are.
- Record the move only as the reason in this Change; the documents name the new path directly.

## Risks / Trade-offs

- None material: both files are prose. `mise run check` runs the Prettier check on Markdown, so
  the table row's padding is formatted by the project's own command.

## Migration Plan

Edit the two files, run `mise run check`, land the Change.
