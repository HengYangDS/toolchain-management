## 1. The plan

- [x] 1.1 Give each named target without an action a reason in `plan.build`; done when a test over an
      npm target and a differently spelled uv target reads the reason in the report and an unchanged
      digest.

## 2. The gate

- [x] 2.1 Compare bundles with process executables in the `app-running` gate; done when tests show a
      refusal for a process in the bundle and a pass for one that only names it in its arguments.

## 3. Verification

- [x] 3.1 Update the guide, DR-0004, DR-0005 and the changelog; done when none of them describes the old
      behaviour.
- [x] 3.2 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.
- [ ] 3.3 Have a reviewer who has not seen the Change review the whole diff; done when each finding is
      answered in code or in the design.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub, and
  reinstall the `toolchain` uv tool.
