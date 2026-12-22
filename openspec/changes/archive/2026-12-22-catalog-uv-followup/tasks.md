## 1. Move the catalog pins

- [x] 1.1 Set `playwright` `spec` to `==1.66.1`; done when reconcile reports no playwright
      difference.
- [x] 1.2 Set `hindsight-embed` `spec` to `==1.3.3`, `with` to `["hindsight-api==1.3.3"]` and
      restore its `hold`; done when reconcile reports no hindsight-embed difference.

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
