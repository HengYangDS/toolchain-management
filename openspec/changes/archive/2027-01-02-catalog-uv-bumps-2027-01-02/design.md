# Design

## Context

`toolchain apply` accepted the upgrade of the uv tool `diff-cover` from 12.1.2 to 12.1.3 and
returned the follow-up `catalog/tools.toml` `uv:diff-cover` -> `==12.1.3`. The catalog is the
host's declaration; the owner's words for the upgrade are the basis for moving the declared pin.

## Goals / Non-Goals

- Goal: the catalog records the exact pin the host now installs.
- Non-goal: changing the host; the apply already did that.

## Decisions

- Record the exact requirement `==12.1.3`, as the uv entry already records exact pins for its
  managed tools.

## Risks / Trade-offs

- An exact pin follows the owner's published upgrades rather than floating; moving it is the same
  decision as the upgrade the owner acknowledged.

## Review

No independent review is required: the Change edits one catalog line and changes no code.
