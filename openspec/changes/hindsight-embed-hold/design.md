## Context

The owner chose all 23 actions of plan `181a4918` on 2026-12-23, including `uv:hindsight-embed`
1.3.3 -> 1.4.0 with its `moves_with` package `hindsight-api`. The catalog still records the hold
that `catalog-uv-followup` restored after the 2026-12-22 upgrade, so the apply stopped at the
`hold` gate.

## Goals / Non-Goals

- Goal: let the owner-confirmed upgrade plan `181a4918` pass the `hold` gate for
  `uv:hindsight-embed` by removing the catalog hold the owner has just overridden.
- Non-goal: changing the planner, the gate or the `spec` pin; the follow-up Change after the
  apply records the installed 1.4.0 versions and restores the hold.

## Decisions

- The hold lives in `catalog/tools.toml` as the host's record of the owner's decision; the
  apply gate is automatic and not acknowledgeable, so the record is changed in a Change of this
  repository, the same way `catalog-uv-followup` restored it after the 2026-12-22 upgrade.

## Risks / Trade-offs

- Until the follow-up Change lands, `toolchain census` reports `hindsight-embed` without a hold
  and `reconcile` reports it differing from the installed 1.3.3 while `spec` still names
  `==1.3.3`; the follow-up Change closes both in the same batch as the apply.
