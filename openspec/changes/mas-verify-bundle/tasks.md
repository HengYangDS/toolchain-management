## 1. Verify the bundle

- [x] 1.1 Read a mas action's version from the bundle's `Info.plist`; done when an upgrade whose app
      has left the mas list is recorded `ok`, and an unchanged or unreadable bundle is recorded
      `verify_failed`.
- [x] 1.2 Refuse a mas plan when mas names no app path; done when a test covers the refusal.
- [x] 1.3 Record each command's start time; done when a test reads the time before the command ran.

## 2. Documentation

- [x] 2.1 Update DR-0009, the upgrade guide and `CHANGELOG.md`; done when Prettier's check passes.

## 3. Verification

- [x] 3.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.
- [x] 3.2 Have a reviewer who has not seen the Change review the whole diff; done when each finding
      is answered in code or in the design.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub, and
  reinstall the `toolchain` uv tool.
