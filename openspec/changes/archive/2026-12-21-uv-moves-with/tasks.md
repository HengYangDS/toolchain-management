## 1. Carry named packages past exact pins

- [x] 1.1 Unpin exact `==` requirements named by `moves_with` or `--package` in `_plan_uv` and
      pin them to the resolved version in `uv.upgrade_command`; done when a plan moves
      `hindsight-api` with `hindsight-embed`.
- [x] 1.2 Lift the `hold` on `hindsight-embed` in `catalog/tools.toml` for the owner's asked
      upgrade; done when `toolchain plan upgrade uv:hindsight-embed` no longer hits the hold gate.
- [x] 1.3 Document the hold gate in `docs/guides/upgrade.md` and add the plan-and-apply
      requirement and scenarios.

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub; then
  plan, confirm the digest with the owner, apply, and land the catalog follow-up Change.
