## 1. Record the uv tool versions

- [x] 1.1 Move `diff-cover` from `==12.1.1` to `==12.1.2` and `graphifyy` from `==0.9.138` to `==0.9.139` in the `uv` list of `catalog/tools.toml`; done when `toolchain reconcile` reports the uv channel agreeing with 29 declared and 29 installed.

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
