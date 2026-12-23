## Context

The 2026-12-23 batch moved three uv tools past their exact catalog pins. The catalog is the
host's record of the installed and intended versions: `spec` names the installed version, and
for `hindsight-embed` the `hold` records the owner's decision that it moves only when the owner
asks, together with `hindsight-api`.

## Goals / Non-Goals

- Goal: bring the three catalog entries back in line with the installed tools and restore the
  `hindsight-embed` hold after the owner's asked upgrade.
- Non-goal: changing the planner, the apply gates or the `moves_with` rule.

## Decisions

- Follow the same shape as `catalog-uv-followup` (2026-12-22): set `spec` and `with` to the
  installed requirements, and restore the hold text that `hindsight-embed-hold` lifted for this
  upgrade.

## Risks / Trade-offs

- Changing the hold text or dropping it would let a later plan move `hindsight-embed` without
  the owner asking; the same text is restored.
- `mlx-audio` and `mlx-vlm` carry only an exact `spec`, no hold, as before this batch.
