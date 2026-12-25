## Context

The owner installed `hermes-conduit` outside this product on 2026-12-25. The catalog is the host's
record of the installed and intended software; a cask that is installed but not declared shows as a
difference on every reconcile.

## Goals / Non-Goals

- Goal: declare the installed cask so that the cask channel agrees again.
- Non-goal: changing the planner, the apply gates, the release age or any other catalog entry.

## Decisions

- Declare the cask with its bare token `hermes-conduit` (tap `homebrew/cask`, read with `brew info
--cask --json=v2`) and the description from that record. A cask entry needs no `spec`: casks are
  not version-pinned in this catalog, as `hermes-desktop` shows.
- The entry sits before `hermes-desktop`, keeping the list's alphabetical order.

## Risks / Trade-offs

- The cask updates itself (`auto_updates` is true), so the declared entry carries no version and
  will not go stale on its own.
- Homebrew records that the cask conflicts with `psiphon-conduit`; that cask is not installed on
  this host (checked 2026-12-25), so the conflict is noted, not acted on.
