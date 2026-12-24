## Context

The 2026-12-24 batch moved two uv tools past their exact catalog pins. The catalog is the host's
record of the installed and intended versions: `spec` names the installed version.

## Goals / Non-Goals

- Goal: bring the two uv catalog entries back in line with the installed tools.
- Non-goal: changing the planner, the apply gates or the release age.

## Decisions

- Follow the same shape as `catalog-uv-140` (2026-12-23): set each `spec` to the installed
  requirement exactly as `toolchain apply` reported it. `graphifyy` keeps its `extras`.

## Risks / Trade-offs

- Pinning exact versions means a later upgrade needs another follow-up Change, as before. This is
  the catalog's existing convention.
