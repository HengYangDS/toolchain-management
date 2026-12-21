## Why

The formula rollback rehearsal passed on this host on 2026-12-20 (`libngtcp2` 1.26.0 -> 1.27.0
-> 1.26.0 with the replaced keg kept), and DR-0005 says rollback is offered only by a later
Change after that rehearsal. The product still refuses every Homebrew receipt, naming the keg
instead of a rollback plan. A real formula upgrade through `toolchain apply` also keeps the
replaced keg, and the verify read takes the last token of `brew list --versions`, which lists
kegs in directory order, so a successful upgrade can be recorded `verify_failed`.

## What Changes

- A plan action carries `commands`, a list of commands run in order; apply records each
  command's output, exit code and timing in the receipt under `runs`, stops at the first
  non-zero exit, and verifies after the last command.
- `toolchain plan rollback` offers a formula rollback while the receipt's recorded replaced
  keg still exists: `brew uninstall --ignore-dependencies --formula <name>` then
  `brew link <name>`, verified against the receipt's previous version. It refuses, naming the
  keg, when the replaced keg is gone or the receipt records none.
- A cask rollback stays not offered, naming the reason. A formula upgrade action records its
  rollback as offered while the replaced keg stays in the Cellar; a cask action as not offered.
- Homebrew verify reads the newest installed version from `brew info --json=v2`, which orders
  installed kegs by version, instead of the last token of `brew list --versions`.
- `docs/decisions/dr-0006-homebrew-formula-rollback.md`, `README.md`,
  `docs/architecture/product.md`, `docs/guides/upgrade.md` and `CHANGELOG.md` describe the
  formula rollback, its limits and the two-command action.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `plan-and-apply`: Homebrew verify reads the newest installed version; a formula rollback
  replays the kept keg with two commands and verifies the previous version; a cask rollback
  stays refused.

## Impact

- Host software: this Change changes no host software; a rollback runs only through
  `toolchain apply` after the owner's yes.
- Plans and receipts: a plan action's `command` becomes `commands` and the receipt records
  `commands` and `runs`. A plan written before this Change re-plans as stale; a receipt written
  before it still rolls back uv, npm and mise actions.
- The stacked Change `plan-apply-rollback`'s spec delta is reworded for commands plural.
- No new dependency; the package stays standard-library only.
