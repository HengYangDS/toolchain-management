# Tasks

## 1. Pin

- [x] 1.1 Move
      (2026-12-27: `mise lock` checked 18 targets, wrote ETHOS 0.3.0-beta.2 for linux-arm64,
      linux-x64 and macos-arm64 and pruned the 0.3.0-beta.1 entry; `mise lock --check --json`
      reports no problem.) `"github:HengYangDS/ethos"` in `.config/mise/config.toml` from
      0.3.0-beta.1 to 0.3.0-beta.2 and regenerate `.config/mise/mise.lock` with native
      `mise lock`; done when the lock holds 0.3.0-beta.2 for the declared platforms and
      `mise lock --check --json` reports no problem.
- [x] 1.2 Rebind
      (2026-12-27: `ethos hook install --root <lane> --runtime <0.3.0-beta.2 runtime> --reason …`
      reported installed; `ethos status --json` reports 0.3.0-beta.2 with no required gap.) the
      repository runtime to 0.3.0-beta.2 with `ethos hook install` and record the rollback
      digest; done when `ethos status --json` reports 0.3.0-beta.2 with no required gap.
- [x] 1.3 Record
      (2026-12-27: the `[Unreleased]` `Changed` section of `CHANGELOG.md` carries the pin move;
      `ethos lane format --check --json` passes.) the move under `Unreleased` in `CHANGELOG.md`.

## 2. Verification

- [x] 2.1
      (2026-12-27 on commit 767671f: `mise run check` passed under host-admission ticket
      67245, queued 18:57:06, admitted 19:09:01, released 19:09:09, exit 0, 5 openspec items
      passed and prettier passed; `ethos prove --readiness --execute` reports `pass observed`.)
      Check the repository on 0.3.0-beta.2; done when `mise run check` passes and
      `ethos prove --readiness --execute` passes.
