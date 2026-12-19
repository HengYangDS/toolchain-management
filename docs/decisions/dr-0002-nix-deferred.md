---
subject: toolchain-management:decision:nix-deferred
role: decision
state: canonical
decision_id: DR-0002
decision_status: accepted
date: 2026-12-17
relations:
  current_owner: ../architecture/product.md
---

# DR-0002: Nix Is Deferred

Purpose: preserve why the host's software is not managed with Nix, nix-darwin or nix-homebrew,
and what would reopen the question.

## Context

Nix's strengths (a content-addressed store, pure derivations, `flake.lock`, rollback between
generations) hold for software that nixpkgs builds. Most of this host's software is not that:
it is Homebrew casks, Mac App Store apps and apps installed by hand, which Homebrew and the App
Store still install under nix-darwin. nix-darwin's Homebrew module writes a Brewfile and runs
Homebrew's bundle command; nix-homebrew manages Homebrew itself and its taps. Neither had been shown to work
with the Homebrew and macOS versions this host runs.

## Decision

The host does not adopt Nix in any form: no Nix installation, no nix-darwin, no nix-homebrew,
no `onActivation.cleanup`. The declaration and the channels of DR-0001 stay as they are.

## Alternatives Rejected

- Nix for the whole host: it adds a second installation owner beside Homebrew, a system volume,
  a daemon, a language and a repair window after each macOS upgrade, while the installs it
  cannot own stay with Homebrew and the App Store.
- nix-darwin as the declaration layer over Homebrew: the Brewfile it writes is what this
  repository already exports, and its compatibility with this host was unproven.
- A Nix development shell in one or two repositories as a pilot: deferred with the rest; a
  repository's development environment belongs to that repository.

## Consequences and Boundary

- Homebrew remains the first choice for host software, with one installation owner per tool.
- The question can be reopened only by the repository's owner.

## Evidence and Revisit

Decided by the repository's owner on 2026-12-17, setting aside the committee's proposal of a
read-only nix-darwin trial. The committee's reports and the chair's ruling are kept as local
evidence under `~/projects/handoffs/toolchain-management-history/docs/`. Revisit when the
owner asks, or when a measured trial shows nix-darwin and nix-homebrew working with this host's
Homebrew and macOS, including install, activation and removal.
