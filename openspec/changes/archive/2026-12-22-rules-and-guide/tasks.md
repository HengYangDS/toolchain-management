## 1. Record the uv catalog follow-up

- [x] 1.1 Add `catalog_followup` to uv upgrade actions in `_plan_uv` and print it in
      `apply.report`; done when a uv entry without `spec` carries the follow-up and one that
      matches carries null.
- [x] 1.2 Write the three `AGENTS.md` rules and the guide notes (npm allow-scripts, uv `--with`,
      post-apply reconcile).

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub,
  reinstall `toolchain`.
