## 1. No step back

- [x] 1.1 Hold a target that is an older release in the npm, uv, pnpm, mise and Go planners; done when
      a test per channel plans no action for one.
- [x] 1.2 Ask npm for outdated globals without its age filter in the census; done when a test reads the
      setting the command gets.

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.
- [ ] 2.2 Have a reviewer who has not seen the Change review the whole diff; done when each finding is
      answered in code or in the design.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub, and reinstall
  the `toolchain` uv tool.
