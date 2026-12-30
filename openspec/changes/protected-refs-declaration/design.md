# Design

## Context

The branch role policy in this repository already names `main` the release branch and `dev` the
accepted branch, and `[release] mirror = "accepted_ff"` was declared on 2026-12-30. The protected
set is derived from that policy; the declaration states it explicitly and fails closed on a
mismatch.

## Goals / Non-Goals

Goals: declare the protected set the policy already computes.

Non-goals: no change to tags, branches, publication peers or closeout behaviour.

## Decisions

- Copy the declaration used by `symphron`, `agentic-workstation-notes`, `dmgr` and
  `agent-skills`: `[protected_refs]` with `branches = ["main", "dev"]`.
- Archive this Change before its single full proof, so the archive needs no separate proof.

## Risks / Trade-offs

- A declaration that differs from the policy now fails closed; that is the intended guard.

## Review

No independent review is required: the Change adds one configuration line and changes no code.
