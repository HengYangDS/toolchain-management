---
subject: toolchain-management:decision:one-declaration
role: decision
state: canonical
decision_id: DR-0001
decision_status: accepted
date: 2026-12-17
relations:
  current_owner: ../../catalog/tools.toml
---

# DR-0001: One Declaration, Native Channels, a Read-Only Reconcile

Purpose: preserve why this host's software is declared in one file, installed by each package
manager itself, and compared with the host by a command that only reads.

## Context

This host installs its user-level software through nine channels: Homebrew taps, formulae and
casks, the Mac App Store, Go, npm, uv, pnpm and mise. Before 2026-12-17 the desired state was a
hand-written Brewfile for the Homebrew channels and prose for the rest, so nothing could say
which installed package was declared, which was missing, and which differed from its pin. A
committee of seven reviewers studied how to manage the toolchain as one thing, including Nix
(see DR-0002).

## Decision

- The desired state of all nine channels is one declaration, `catalog/tools.toml`. Every other
  view of it, such as a Brewfile for Homebrew's bundle command, is generated from it and is not tracked.
- Each channel keeps its own installer and its own record of what it installed: Homebrew's
  Cellar, uv's tool receipts, npm's and pnpm's global prefixes, mise's global configuration.
  The declaration never copies such a record.
- A read-only reconcile compares the declaration with the host per channel and reports three
  kinds of difference: declared but not installed, installed but not declared, and a declared
  entry whose installed version or requirement differs. A formula counts as installed by request
  when Homebrew says so, including formulae that are not leaves.

## Alternatives Rejected

- Nix as the one declaration and installer: see DR-0002.
- Keeping the hand-written Brewfile as the source and adding the other channels beside it: two
  sources for Homebrew, and no place for uv pins or mise versions.
- A reconcile that also repairs the host: it would change software on a reading, which DR-0003
  allows only after a shown plan and a yes.

## Consequences and Boundary

- A change of desired state is a change to `catalog/tools.toml`, landed like any other change of
  this repository; reconcile shows the difference until it lands.
- Reconcile reports and exits 1 on a difference; it never installs or removes.
- Repository dependencies, Skills, local model weights and the other sources listed under
  `unmanaged` in `catalog/policy.toml` are outside the declaration.

## Evidence and Revisit

Decided by the repository's owner on 2026-12-17, after the committee's report and a one-page
explanation. The committee's originals, the research and the plan of that day are kept as local
evidence under `~/projects/handoffs/toolchain-management-history/docs/`. Revisit if a channel
appears whose installed state no tool can read.
