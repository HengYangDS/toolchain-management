## 1. Plan actions carry commands

- [x] 1.1 Change every plan action from `command` to `commands`, a list of commands; done when
      the uv, npm, mise and Homebrew upgrade plans and the uv, npm and mise rollback plans each
      hold a one-command list and `plan.report` prints one `command:` line per command.
- [x] 1.2 Change `apply` to run an action's commands in order, record each run's command,
      start time, seconds, exit code, stdout and stderr under the action's `runs`, stop the
      action at the first non-zero exit and verify after the last command; done when the apply
      suite covers a passing run, a first-command failure and a two-command action.

## 2. Homebrew formula rollback

- [x] 2.1 Add `uninstall_command` and `link_command` to the Homebrew channel helpers; done when
      the helper tests assert `brew uninstall --ignore-dependencies --formula <name>` and
      `brew link <name>`.
- [x] 2.2 Plan a formula rollback from a receipt whose recorded replaced keg exists: both kegs
      as in-use paths, verify the previous version, and notes for what stays installed; refuse
      a missing keg naming its path, a receipt with no keg, and a cask action; done when the
      plan tests cover each case.
- [x] 2.3 Record rollback as offered for a formula upgrade action while the replaced keg stays
      and not offered for a cask, and have the failed-batch report name the rollback plan and
      keg for rollbackable actions and the cask refusal for casks; done when the plan and
      report tests cover both.

## 3. Homebrew verify

- [x] 3.1 Read the installed version from `brew info --json=v2` (formula `installed` last
      entry, cask `installed` string) instead of the last token of `brew list --versions`; done
      when the verify tests cover a formula with the replaced keg kept and a missing formula.

## 4. Documentation

- [x] 4.1 Write `docs/decisions/dr-0006-homebrew-formula-rollback.md` and list it in
      `docs/decisions/README.md`; done when Prettier's check passes.
- [x] 4.2 Update `README.md`, `docs/architecture/product.md`, `docs/guides/upgrade.md`
      (rollback table and Not verified) and `CHANGELOG.md`; reword the stacked
      `plan-apply-rollback` delta for commands plural; done when the check passes.

## 5. Verification

- [x] 5.1 Run `mise run check`; done when the suite, coverage, OpenSpec validation and Prettier
      pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
- Reinstall the installed `toolchain` uv tool from the accepted checkout.
