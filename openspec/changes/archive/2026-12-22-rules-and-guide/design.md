## Context

See proposal.md - Why. `catalog_followup` existed for mise entries with a pinned `version`
(`plan_upgrade.py`); uv actions had no such key and `apply.report` printed only
`version = ...`. The guide had no npm allow-scripts note; the repository rules did not yet hold
the three items from the 12-20 and 12-22 retrospectives.

## Goals / Non-Goals

- Goals: a uv upgrade tells the operator the catalog `spec` and `with` to set; the rules and
  guide carry the lessons of errors 297, 301, 306, 310 and the npm allow-scripts note.
- Non-Goals: writing the catalog from apply; changing the mise follow-up shape; npm entries
  have no version in the catalog schema and are unchanged.

## Decisions

- Compute the follow-up from the same comparison `uv._difference` uses: the declared main
  requirement from the catalog entry and the expanded `with` list against the main requirement
  and other receipt requirements after the upgrade. Null when both match.
- `apply.report` prints `spec = ... , with = ...` for a follow-up without `version`, keeping
  the mise line unchanged.
- The guide states that `catalog_followup` covers mise entries only and that the post-apply
  reconcile check decides for uv.

## Risks / Trade-offs

- A catalog entry whose `with` uses a relative file URL is compared after `expand_file_urls`
  against the absolute URL the receipt records; the same normalization as `uv._difference`.
- The follow-up `spec` always names `==<target>`, even when the entry's `spec` was a different
  pin; the operator still applies it through a catalog Change.

## Migration Plan

Run `mise run check`, land the Change, reinstall the `toolchain` uv tool.
