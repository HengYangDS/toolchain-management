## Context

See proposal.md - Why. The guide says to move the `spec` (or `version`) of every declared entry
`toolchain reconcile` reports as differing after an upgrade; the catalog records the installed
pin of a uv tool.

## Goals / Non-Goals

- Goals: `toolchain reconcile` reports all 9 channels agreeing after the graphifyy upgrade.
- Non-Goals: touching any other entry or file.

## Decisions

- Set `graphifyy`'s `spec` to `==0.9.132`, keeping its `extras = ["mcp", "sql"]`.

## Risks / Trade-offs

- None material: a catalog-only change.

## Migration Plan

Edit `catalog/tools.toml`, run `mise run check`, land the Change, then `toolchain reconcile`.
