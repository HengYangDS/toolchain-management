# Design

## Context

`toolchain apply` accepted the upgrades of the uv tools `arize-phoenix`, `diff-cover` and
`graphifyy` and returned a follow-up for each in `catalog/tools.toml`. The catalog is the host's
declaration; the owner's words for the upgrade are the basis for moving the declared pins.

## Goals / Non-Goals

- Goal: the catalog records the exact pins the host now installs.
- Non-goal: changing the host; the apply already did that.

## Decisions

- Record the exact requirements the apply returned, as the uv entries already record exact pins.

## Risks / Trade-offs

- Exact pins follow the owner's published upgrades rather than floating; moving them is the same
  decision as the upgrade the owner acknowledged.

## Review

No independent review is required: the Change edits three catalog lines and changes no code.
