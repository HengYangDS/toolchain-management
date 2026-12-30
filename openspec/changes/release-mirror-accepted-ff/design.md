# Design

## Context

Without a mirror declaration the release branch is `independent`, so a closeout moves only the
accepted branch and `main` lags. With `mirror = "accepted_ff"` a closeout fast-forwards the release
branch to the accepted head.

## Goals / Non-Goals

Goals: `main` follows `dev` at closeout without a release tag.
Non-goals: no change to tags, version files or publication peers.

## Decisions

- Declare the mirror in `.ethos/release.toml`, the binding the paradigm already reads, matching
  `ethos`, `symphron`, `agentic-workstation-notes`, `dmgr`, `filmkit`, `memory-ops` and
  `agent-skills`.

## Risks / Trade-offs

- From now on `main` moves only with a closeout; a manual push of `dev` to `main` without a
  closeout is no longer the way.

## Review

No independent review is required: the Change adds one configuration line and changes no code.
