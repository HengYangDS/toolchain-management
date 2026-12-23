## Context

DR-0009 chose the mas list as the source of the installed version and rejected the bundle's
`Info.plist`. The 2026-12-23 receipt is new evidence: just after an upgrade the list can omit the
app. On the same day all 21 installed App Store apps read the same version in both places.

## Goals / Non-Goals

- Goal: a completed App Store upgrade is recorded `ok`, and one that changed nothing still fails.
- Goal: a receipt gives the time each command started.
- Non-goal: changing how the planner finds outdated apps, or what makes a confirmed plan stale.

## Decisions

- Read the bundle, not the list. The bundle is what the upgrade replaces, and reading it needs no
  index. Waiting for the list was rejected: how long indexing takes is unknown.
- Refuse a plan without an app path, since neither the running-app gate nor verify could then
  look at the app.
- An unreadable or malformed `Info.plist` is a failed verify, as every other failed read is.

## Risks / Trade-offs

- An upgrade that moved the app to another path would fail verification. mas replaces the bundle
  in place, as its output for WPS Office showed.
