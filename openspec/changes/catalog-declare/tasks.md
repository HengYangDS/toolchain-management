## 1. Catalog

- [x] 1.1 Declare `cosign` in the formula list and `rust-anything` in the npm list of
      `catalog/tools.toml`; done when the repository catalog test loads both entries.

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, coverage, OpenSpec validation and Prettier
      pass.
- [ ] 2.2 After the Change lands on `dev`, run `toolchain reconcile`; done when all 9 channels
      agree.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
