---
subject: toolchain-management:decision:governed-product
role: decision
state: canonical
decision_id: DR-0003
decision_status: accepted
date: 2026-12-19
relations:
  current_owner: ../architecture/product.md
---

# DR-0003: A Governed Product That Changes Software Only After a Yes

Purpose: preserve why this repository became a product with one command, governed by ETHOS,
with the host's rules as configuration, and why it changes software only after a shown plan and
an explicit yes.

## Context

Until 2026-12-19 the repository held two scripts, a 209-line runbook and dated records. Every
upgrade was a session reading the runbook and typing its commands. Two rollback rehearsals
nearly failed to restore the original state because a command replayed by hand dropped a
receipt option. Rules that people had to remember (the release age, the pins, who may refresh
Homebrew) lived in prose. A market survey found no tool that reads uv's tool receipts, which hold
this host's most delicate pins.

## Decision

- The repository is a product: one command, `toolchain`, with a JSON form of every report.
- The engine (`src/toolchain_management/`) knows how each package manager works and nothing
  about this host. The host's choices (tools, versions, holds, the source of the release age,
  the actors who may act, the owners of what is not managed here) are configuration in
  `catalog/`.
- ETHOS governs the repository: it is adopted, follows the repository paradigm, and every change
  lands through a Work Lane with a proof.
- The product changes host software only after it has shown the plan and received an explicit
  yes for exactly that plan. No schedule, daemon or reading applies a change on its own.
- The work comes in three phases: the read-only product; plan, apply and rollback for uv, npm and
  mise; the other channels and the upgrade guide driven by the product.

## Alternatives Rejected

- Adopting workstation-steward as the engine: it has no uv or pnpm provider, and its own release
  age would be a second source beside mise's.
- ETHOS conformance with the two scripts kept as they were: it does not give the product form,
  and the rules would stay in prose.
- Applying upgrades unattended once the census passes them: the owner keeps the decision.

## Consequences and Boundary

- Phase 1 is read-only: `status`, `reconcile`, `census` and `export`.
- A catalog-only change costs a Work Lane and a proof. If one takes more than 30 minutes end to
  end, the catalog moves to a separate instance repository that this engine reads.
- The product never removes software the catalog does not declare unless the removal is
  requested by name, and offers no rollback that has not been rehearsed.

## Evidence and Revisit

Decided by the repository's owner on 2026-12-19, approving the product design kept as local
evidence under `~/projects/handoffs/2026-12-19-toolchain-product/`. The OpenSpec Change
`adopt-ethos` carries phase 1. Revisit if the catalog-only cost exceeds the bound above, or if
the owner withdraws the yes requirement.
