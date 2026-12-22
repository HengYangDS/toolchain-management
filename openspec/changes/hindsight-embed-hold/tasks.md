## 1. Lift the hold

- [x] 1.1 Remove the `hold` from the `hindsight-embed` entry in `catalog/tools.toml`; done when
      `toolchain plan upgrade` no longer reports the `hold` gate for `uv:hindsight-embed`.

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
- After the owner-confirmed apply, a follow-up Change sets `hindsight-embed` `spec` to `==1.4.0`,
  `with` to `["hindsight-api==1.4.0"]` and restores the hold.
