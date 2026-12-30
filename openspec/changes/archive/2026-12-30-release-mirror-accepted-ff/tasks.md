## 1. Declare the mirror

- [x] 1.1 `.ethos/release.toml`: the `[release]` table gains `mirror = "accepted_ff"`; done when `ethos status` passes and the following closeout fast-forwards `main` to the accepted head.

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
