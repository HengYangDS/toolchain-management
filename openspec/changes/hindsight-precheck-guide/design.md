## Context

D-42's local bound lives in a file a Hindsight upgrade replaces. The guide already records the
after-upgrade hash check (`docs/guides/upgrade.md`, "Checks after each batch") and
`catalog/policy.toml` carries an `unchanged` check on that file, which fails after an upgrade
until the bound is re-applied. What was missing is the step before: reading D-42 and arranging
the re-apply with memory-ops, so the upgrade is planned with its aftermath rather than found by a
failing check afterwards.

## Goals / Non-Goals

- Goal: the guide's uv step names D-42, the record with the patch and rollback copies, and the
  memory-ops hand-off before the apply.
- Non-goal: changing the check, the plan/apply gates or the memory-ops procedure.

## Decisions

- Put the pre-upgrade sentence in the uv step of Order, where a session plans the batch, and
  point to the existing after-batch hash check instead of repeating it, so the fact has one
  home. Name the record paths the memory-ops mechanisms doc already names, not a copy of them.

## Risks / Trade-offs

- None for the host: the guide changes text only. A reader who skips it still meets the failing
  `unchanged` check after the apply.
