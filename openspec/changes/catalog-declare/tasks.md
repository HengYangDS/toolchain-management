## 1. Catalog

- [x] 1.1 Declare `cosign` in the formula list and `rust-anything` in the npm list of
      `catalog/tools.toml`; done when the repository catalog test loads both entries.

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, coverage, OpenSpec validation and Prettier
      pass.
- [x] 2.2 Run `toolchain reconcile` against the Change's catalog; done when the Homebrew formula
      and npm channels agree, the uv channel differing only in the catalog path the wheel resolves
      under until the Change lands.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
