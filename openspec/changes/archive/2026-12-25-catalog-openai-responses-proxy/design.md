## Context

The owner installed `openai-responses-proxy-rust` outside this product on 2026-12-25. The catalog
is the host's record of the installed and intended software; a formula that is installed but not
declared shows as a difference on every reconcile.

## Goals / Non-Goals

- Goal: declare the installed formula so that the formula channel agrees again.
- Non-goal: changing the planner, the apply gates, the release age or any other catalog entry.

## Decisions

- Declare the formula with its bare token `openai-responses-proxy-rust` (tap `hengyangds/tap`, read
  with `brew info`) and the description from that record. Like the tap's other formula entries, no
  `spec` is set: formulae are not version-pinned in this catalog.
- The entry sits between `open-code-review` and `openapi`, keeping alphabetical order.
- The tap `hengyangds/tap` is already declared (trusted), and the cask `aigw` from it is declared,
  so only this formula entry is added.

## Risks / Trade-offs

- The formula moves with `brew upgrade`; the declared entry carries no version and will not go
  stale on its own.
