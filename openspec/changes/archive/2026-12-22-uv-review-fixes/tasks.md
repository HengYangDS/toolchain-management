## 1. Review fixes

- [x] 1.1 `_plan_uv`: hold the tool unless the installed upload time is read and outside the
      window; fall back to moving only named `--package`s when the compile resolves the tool
      to its installed version; fail when a carried package is not `name==<version>` in the
      compile output.
- [x] 1.2 `uv.catalog_followup`: take `spec` from the main requirement the receipt will hold;
      `apply.report` prints `none` when it is null.
- [x] 1.3 Fix the guide's catalog follow-up bullet and add the regression tests.

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub,
  reinstall `toolchain`.
