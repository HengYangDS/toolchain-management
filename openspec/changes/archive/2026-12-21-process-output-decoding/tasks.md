## 1. Fix and test

- [x] 1.1 Decode `process.run` output as UTF-8 with replacement; done when a test shows a
      command writing invalid bytes to stdout and stderr returns text with the replacement
      character and its exit code.
- [x] 1.2 State the decoding rule in the plan-and-apply spec; done when `openspec validate`
      passes.

## 2. Documentation

- [x] 2.1 Add the CHANGELOG entry; done when `mise run check` passes.

## 3. Verification

- [x] 3.1 Run `mise run check`; done when the suite, coverage, OpenSpec validation and Prettier
      pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
- Reinstall the installed `toolchain` uv tool from the accepted checkout.
- Apply the approved Homebrew plan `be8061cd` again under a host ticket.
