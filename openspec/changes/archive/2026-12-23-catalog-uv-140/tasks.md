## 1. Record the installed uv versions

- [x] 1.1 Set `hindsight-embed` `spec` to `==1.4.0`, `with` to `["hindsight-api==1.4.0"]` and
      restore its `hold`; done when `toolchain reconcile` reports no hindsight-embed difference.
- [x] 1.2 Set `mlx-audio` `spec` to `==0.6.13` and `mlx-vlm` `spec` to `==0.8.6`; done when
      `toolchain reconcile` reports no mlx-audio or mlx-vlm difference.

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
