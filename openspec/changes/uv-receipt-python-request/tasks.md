## 1. The request

- [x] 1.1 Keep a recorded python that is not an absolute path as a request in `receipt_python`, and
      name only an unusable absolute path in `dropped_python`; done when tests cover `"3.12"`, a
      missing absolute path, an existing executable and a non-executable file.
- [x] 1.2 Name the rule in the design and the changelog; done when `mise run check` passes.

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.
- [x] 2.2 Have a reviewer who has not seen the Change review the whole diff; done when each finding
      is answered in code or in the design.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub, and
  reinstall the `toolchain` uv tool.
