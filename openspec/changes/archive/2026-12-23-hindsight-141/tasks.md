## 1. Upgrade and record

- [x] 1.1 Apply the plan the owner confirms, with the `hindsight-embed` hold lifted in this lane's
      catalog; done when its receipt records every action `ok`.
- [x] 1.2 Record the installed uv versions and restore the hold; done when `toolchain reconcile`
      reports no uv difference.
- [x] 1.3 Report a replaced `consolidator.py` after a `hindsight-embed` upgrade; done when the catalog
      loads with the check.

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
