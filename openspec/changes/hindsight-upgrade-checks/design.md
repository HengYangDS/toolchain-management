## Context

See proposal.md - Why. The D-42 record keeps the local bound in vendor source with the
software-supply-chain session as its owner and its removal condition asks for a check before
each upgrade. The Hindsight audit of 12-22 reported the bound gone from the installed 1.3.3 and
said the memory-ops session, which owns Hindsight, re-ports it and was reminded.

## Goals / Non-Goals

- Goals: the upgrade guide names the bound and its owner check in the Hindsight after-upgrade
  list, and its C-33 commands run where the scripts live today.
- Non-Goals: re-applying the bound in the installed package; changing the audit prompt or its
  5b hash (memory-ops and the audit own those).

## Decisions

- Add one bullet after the C-33 bullet: the bound is dropped by an upgrade, memory-ops re-applies
  it, and the file hash is checked against the recorded bounded file; include the 2026-12-22
  hashes as the dated record.
- Replace `~/projects/agentic-workstation-notes/hindsight-ext` with `~/projects/memory-ops/hindsight`
  in the two C-33 commands; both were run from the new path on 2026-12-22 (75 tests passed;
  `date_audit.py 1` exited 0).

## Risks / Trade-offs

- The hashes in the guide are the 1.3.2 bounded and stock 1.3.3 files; after memory-ops re-ports
  the bound to 1.3.3 the recorded bounded hash changes, as with D-42's own history entries.

## Migration Plan

Edit `docs/guides/upgrade.md`, run `mise run check`, land the Change.
