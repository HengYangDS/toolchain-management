## 1. The listing

- [x] 1.1 Read the global tools with `mise -C <home> ls --global --json` in `reconcile` and `rows`;
      done when a test asserts the command and the existing mise tests stub that command.
- [x] 1.2 Name the rule in the specification and the changelog; done when `mise run check` passes.

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.
- [x] 2.2 Have a reviewer who has not seen the Change review the whole diff; done when each finding
      is answered in code or in the design.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub, and
  reinstall the `toolchain` uv tool.
