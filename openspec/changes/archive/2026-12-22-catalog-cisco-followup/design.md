## Context

See proposal.md - Why. The guide says to move the `spec` (or `version`) of every declared entry
`toolchain reconcile` reports as differing after an upgrade; the catalog records the installed
pin of a uv tool.

## Goals / Non-Goals

- Goals: `toolchain reconcile` reports all 9 channels agreeing after the cisco-ai-skill-scanner
  upgrade.
- Non-Goals: touching any other entry or file.

## Decisions

- Set `cisco-ai-skill-scanner`'s `spec` to `==2.3.4`.

## Risks / Trade-offs

- None material: a catalog-only change.

## Migration Plan

Edit `catalog/tools.toml`, run `mise run check`, land the Change, then `toolchain reconcile`.
