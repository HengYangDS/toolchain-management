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
- An unreadable or malformed `Info.plist` is a failed verify, as every other failed read is. The
  independent review found that a malformed plist could raise an error verify did not catch, which
  left the receipt at `running`; verify now turns any error into a failed verification, because the
  action's commands have already run.

## Risks / Trade-offs

- An upgrade that moved the app to another path would fail verification. mas replaces the bundle
  in place, as its output for WPS Office showed.
- An iPhone or iPad app keeps its `Info.plist` under `Wrapper/` and would fail verification. None of
  the 21 installed apps is one.

## Review

One reviewer who had not seen the Change read commit `e7d4ad7` on 2026-12-23 and reported five
findings: the uncaught plist errors, a guide bullet that contradicted itself, an inference written
as fact, a wrong reason for the absent password prompt, and wording. All five are answered in this
Change.
