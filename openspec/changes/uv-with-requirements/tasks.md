## 1. Pass extra requirements with --with

- [x] 1.1 Add `uv.requirement_args` and use it in `uv.upgrade_command` and `uv.replay_command`,
      the tool's own requirement first; pass the name from `plan_rollback`.
- [x] 1.2 Update the plan and helper tests for the `--with` form and the reordered replay.
- [x] 1.3 Add the plan-and-apply requirement and scenarios.

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
