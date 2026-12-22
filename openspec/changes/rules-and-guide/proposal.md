## Why

On 2026-12-22 the apply of `uv:graphifyy` and `uv:cisco-ai-skill-scanner` reported an empty
`catalog_followup` while `toolchain reconcile` then showed each entry differing: the catalog
entry had no `spec` and the upgrade pinned the receipt. The product's `catalog_followup` covers
only mise entries, and the guide's Hindsight, npm allow-scripts and uv `--with` notes were
missing; the repo rules from the 12-20 and 12-22 retrospectives (clock times from `date`,
waiting items from the same turn's readings, `--change` / `ETHOS_CHANGE` for archived-head
proofs) were not written yet.

## What Changes

- `_plan_uv` records a `catalog_followup` (`spec` and `with`) when the catalog's declared
  requirement or `with` list differs from what the receipt will hold after the upgrade, and
  `apply.report` prints it.
- `AGENTS.md`: clock times only after `date`; waiting and to-do items from the same turn's
  readings; archived-head proofs and closeout pass `--change`, publish takes `ETHOS_CHANGE`.
- `docs/guides/upgrade.md`: npm 12 `allow-scripts` note, uv `--with` note, and the post-apply
  reconcile check with the uv catalog follow-up.
- A plan-and-apply requirement with two scenarios.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `plan-and-apply`: a uv upgrade records the catalog follow-up it leaves.

## Impact

`src/toolchain_management/plan_upgrade.py`, `src/toolchain_management/apply.py`,
`tests/test_plan.py`, `AGENTS.md`, `docs/guides/upgrade.md`, `CHANGELOG.md` and the
plan-and-apply specification.
