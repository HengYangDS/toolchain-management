## 1. The fallback

- [x] 1.1 Add `uv.receipt_python` and pass `--python` from the receipt only while it exists, in
      `replay_command` and `upgrade_command`; done when a test covers a missing path and an existing
      one for both commands.
- [x] 1.2 Add the plan and rollback notes for a dropped interpreter and name the rule in the upgrade
      guide; done when a test reads the note.

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.
- [x] 2.2 Have a reviewer who has not seen the Change review the whole diff; done when each finding
      is answered in code or in the design.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub, and
  reinstall the `toolchain` uv tool.
