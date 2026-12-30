## 1. Record the uv tool versions

- [x] 1.1 Move `arize-phoenix` from `==23.3.0` to `==23.4.0`, `diff-cover` from `==12.0.0` to `==12.1.0` and `graphifyy` from `==0.9.136` to `==0.9.137` in the `uv` list; done when `toolchain reconcile` reports the uv channel agreeing with 29 declared and 29 installed.

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
