---
subject: toolchain-management:decision:plan-and-apply
role: decision
state: canonical
decision_id: DR-0004
decision_status: accepted
date: 2026-12-19
relations:
  current_owner: ../architecture/product.md
  constrained_by: dr-0003-governed-product.md
---

# DR-0004: Plan, Apply and Rollback for uv, npm and mise

Purpose: preserve how phase 2 binds an apply to the plan the owner saw, which gates guard it,
what a receipt keeps, and the limits of the uv rollback.

## Context

DR-0003 fixed the rule that the product changes host software only after a shown plan and an
explicit yes. The product design of 2026-12-19 described the contract; the Change
`plan-apply-rollback` builds it for the three channels whose rollback had been rehearsed. A uv
receipt may pin its whole closure or only its requirement, and the rehearsal of 2026-12-19 showed
that replaying a receipt without its options loses the receipt's index and link mode.

## Decision

- The plan digest is the SHA-256 of the canonical JSON of the request, the two catalog file
  hashes, the observations and the actions; time and gate results stay out, and the age is judged
  at apply time, so a plan does not go stale when a release crosses the age. The observations of an
  upgrade hold only what its commands rest on, such as the executable and prefix, so another version
  of a tool, global, app or cask the plan does not move leaves it valid (Change `plan-scope`,
  2026-12-23, after `apply` refused three confirmed plans). The names of outdated formulae stay for
  a formula action, because Homebrew's upgrade moves outdated dependents too. Why a uv tool was held is
  reported and stays out of the digest, and so is why any other named target has no action (Change
  `plan-says-why`, 2026-12-24).
- Apply re-plans the same request and refuses a stale plan before any gate or action.
  Acknowledgements are named on the command line with `--ack` and one of `in-use`, `proof-bound`,
  `coordinate` or `age`; the age acknowledgement also needs the owner's words
  (`--owner-words`), and all are recorded in the receipt.
- A uv upgrade resolves the new closure by compiling the pinned requirements with the previous
  freeze, moving only the named tool, its `moves_with` packages and `--package` names, and
  installs with the pins as constraints. A uv rollback replays the saved receipt with its
  constraints, overrides, interpreter and options; a receipt without constraints cannot be
  restored byte for byte and the plan says so. A mise rollback of a `latest` entry asks for the
  saved version, because asking for `latest` again would resolve the new latest.
- Apply never rolls back by itself: a failed command, a failed verify or a failed check ends the
  run and names the rollback plan. Apply prints the catalog follow-up and does not write the
  repository.

## Alternatives Rejected

- A rollback that installs the recorded old version without replaying the receipt: it restores
  the version but not the extras, overrides, interpreter or options the receipt recorded.
- Keeping only a receipt's versions instead of its before files: without the files, neither a
  byte-for-byte comparison nor a faithful replay is possible.
- Applying the upgrade unattended once the census passes the age: the owner keeps that decision,
  as DR-0003 records.

## Consequences and Boundary

- Phase 2 covers uv, npm and mise only; Homebrew, pnpm, mas, Go, taps, install, uninstall and
  service restarts wait for phase 3.
- The actor check is a declared name in `execution.actors`, not a cryptographic identity.
- The in-use probe for uv, npm and mise matches processes with pgrep against the tool's paths; it
  can match a shell that mentions the path, and the in-use acknowledgement records the choice.

## Evidence and Revisit

Decided by the repository's owner on 2026-12-19 with the approval of the product design
(`~/projects/handoffs/2026-12-19-toolchain-product/design.md`). The OpenSpec Change
`plan-apply-rollback` carries it. Revisit if phase 3 adds a channel that keeps state no receipt
can replay.
