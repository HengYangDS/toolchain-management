## Why

The host's shared rules moved from `~/projects/agentic-workstation-notes/rules/` to
`~/projects/agent-rules/rules/` (announced by the notes session, 2026-12-21). This repository's
`AGENTS.md` and `docs/guides/upgrade.md` still point a reader at the old `rules/AGENTS.md` path,
which no longer exists.

## What Changes

- `AGENTS.md` names the shared rules at `~/projects/agent-rules/rules/AGENTS.md`.
- `docs/guides/upgrade.md`'s Memory row names rule 9 of "Host admission" at
  `~/projects/agent-rules/rules/AGENTS.md`.
- No engine code or command behavior changes; references to the notes repository's other files
  (its `libexec/` scripts and `hindsight-ext/`) stay, since those did not move.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This is a path correction in two documents; the Change sets `skip_specs: true`.

## Impact

Only `AGENTS.md` and `docs/guides/upgrade.md`.
