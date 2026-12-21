## Context

See proposal.md - Why. `moves_with` and `--package` name packages that may move beside the tool
(DR-0004). `_plan_uv` passed them to `uv pip compile` as `-P`, and `upgrade_command` rewrote only
the main requirement. A receipt requirement with an exact pin, such as `hindsight-api==1.3.2`,
stayed pinned in the compile input and in the install command, so the named package could not
move. The catalog's `hold` gate also refuses any upgrade of a held entry; the owner's ask is the
condition the hold names.

## Goals / Non-Goals

- Goals: a package named by `moves_with` or `--package` moves to the newest version the
  release-age window allows even when the receipt pins it with `==`; the install command and the
  receipt pin it to the resolved version; the hold is lifted through the catalog.
- Non-Goals: changing how the main tool's own requirement is resolved or gated; adding a new
  override for the hold gate; updating `hindsight-embed`'s catalog `spec` and `with` in this
  Change (a follow-up Change does that after the apply).

## Decisions

- Unpin only exact `==` pins on carried packages; a range such as `<2` stays as written, since
  the compile already respects it and the catalog may declare it.
- `uv.upgrade_command` takes an optional `moved` map from normalized name to pinned requirement
  text, so the install command records the resolved version for each carried package instead of
  the old pin.
- The catalog change removes only the `hold` on `hindsight-embed`; after the apply a follow-up
  Change sets `spec = "==1.3.3"`, `with = ["hindsight-api==1.3.3"]` and restores the hold text.

## Risks / Trade-offs

- A carried package pinned to an older version because of a compatibility hold would now move to
  the newest allowed version; the catalog's `hold` on the tool remains the brake, and the tool's
  other pins stay in the compile as constraints.
- The plan digest changes for any tool whose receipt pins a carried package exactly.

## Migration Plan

Run `mise run check`, land the Change, reinstall the `toolchain` uv tool, plan
`uv:playwright uv:hindsight-embed`, confirm the digest with the owner, apply, then land the
catalog follow-up.
