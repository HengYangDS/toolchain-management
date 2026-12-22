## Context

See proposal.md - Why. The holds and version pins are host decisions in `catalog/tools.toml`.
Change `uv-moves-with` lifted the `hold` on `hindsight-embed` for the owner's asked upgrade; the
apply ran with `--ack in-use` while the Hindsight launchd service ran from the tool directory,
and the service was restarted afterwards.

## Goals / Non-Goals

- Goals: the catalog names the installed versions of the two uv tools so `toolchain reconcile`
  agrees on all 9 channels.
- Non-Goals: touching any other entry or file.

## Decisions

- Set each entry's `spec` (and `hindsight-embed`'s `with`) to what its receipt now records.
- Restore `hindsight-embed`'s `hold` with the previous text: the owner's decision to keep the
  pair pinned until asked again still stands after this move.

## Risks / Trade-offs

- None material: a catalog-only change. The next census reports `hindsight-embed` as held again,
  moving only when the owner asks.

## Migration Plan

Edit `catalog/tools.toml`, run `mise run check`, land the Change, then `toolchain reconcile`.
