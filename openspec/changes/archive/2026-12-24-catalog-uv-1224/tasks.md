## 1. Record the installed uv versions

- [x] 1.1 Set `arize-phoenix` `spec` to `==23.3.0`; done when `toolchain reconcile` reports no
      arize-phoenix difference.
- [x] 1.2 Set `graphifyy` `spec` to `==0.9.133`, keeping `extras = ["mcp", "sql"]`; done when
      `toolchain reconcile` reports no graphifyy difference.

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
