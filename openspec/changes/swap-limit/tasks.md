## 1. The memory gate

- [x] 1.1 Compare swap used with the declared limit alone; done when a test passes a nearly full small
      swap file and refuses one at the declared limit.

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.
- [x] 2.2 Have a reviewer who has not seen the Change review the whole diff; done when each finding is
      answered in code or in the design.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub, and reinstall
  the `toolchain` uv tool.
