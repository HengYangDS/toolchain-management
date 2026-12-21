## Context

See `proposal.md` for why. DR-0005 and its OpenSpec Change `homebrew-plan-apply` put Homebrew
formulae and casks under the phase 2 plan-and-apply contract and deferred rollback until task
7.2 rehearsed it. That rehearsal ran on 2026-12-20 (`~/projects/handoffs/2026-12-20-host-upgrade/README.md`,
Task 7.2): `HOMEBREW_NO_INSTALL_CLEANUP=1 brew upgrade --formula libngtcp2` left the 1.26.0 keg
in the Cellar; `brew uninstall --ignore-dependencies --formula libngtcp2` removed the 1.27.0
keg and left the 1.26.0 keg unlinked; `brew link libngtcp2` linked it. The bottle-install path
without the old keg was not rehearsed.

## Goals / Non-Goals

**Goals:**

- Offer formula rollback through `toolchain plan rollback` and `toolchain apply` for a receipt
  whose replaced keg is still in the Cellar, and say plainly when it is not offered.
- Make a real formula upgrade verify correctly while the replaced keg is kept.

**Non-Goals:**

- Cask rollback: Homebrew keeps no previous copy of a cask's app bundle.
- Rolling back without the kept keg by reinstalling a fetched bottle; that path is not
  rehearsed on this host.
- Install and uninstall as verbs, and the remaining phase 3 Changes (pnpm, Go and taps, mas,
  the guide rewrite).

## Decisions

### D1. An action carries a list of commands

A formula rollback needs two commands in order, `brew uninstall --ignore-dependencies --formula
<name>` and `brew link <name>`, and the product runs argv lists without a shell. Every plan
action therefore carries `commands: [[argv, ...], ...]`; single-command actions hold one entry.
Apply runs the commands in order, records each run's command, start time, seconds, exit code,
stdout and stderr under the receipt action's `runs`, stops the action at the first non-zero
exit, and verifies the channel after the last command. One shape for every action keeps the
receipt and the report single-owner; a second field for "the other command" would not.

### D2. Formula rollback replays the kept keg

`_homebrew_rollback` plans, for a formula action that ran, one action from the receipt's `to`
to its `from` with the two commands above, in-use paths and lsof paths of both the kept keg
(from the receipt's `state.keg`) and the newer keg (`<keg parent>/<to>`), and verify
`installed = from`. The plan refuses, naming the keg path, when the recorded replaced keg is
not a directory: a cleanup removed it and the product offers no rollback without it. A receipt
that records no keg is refused the same way. A cask action is refused with the reason that
Homebrew keeps no previous copy of a cask's app bundle. The plan notes that dependencies
installed for the newer version stay installed.

The in-use gate checks the rollback like any other action: a process running from either keg
refuses unless `--ack in-use` is given. The other gates judge upgrades only.

### D3. Upgrade plans say when rollback is offered

A formula upgrade action records `rollback.offered = true` with the note that rollback is
offered while the replaced keg stays in the Cellar and `brew cleanup` removes it. A cask
action records `offered = false` with the reason. A failed batch's report names `plan rollback
<receipt>` for rollbackable actions, the replaced kegs a formula rollback needs, and the cask
refusal for casks that ran.

### D4. Verify reads the newest installed version from `brew info`

`brew list --versions` lists kegs in directory order; the 7.2 rehearsal saw `libngtcp2 1.27.0
1.26.0`, newest first, while the old code took the last token. `brew info --json=v2 --formula
<name>` returns `installed` sorted by Homebrew's version order, and `brew info --json=v2 --cask
<token>` returns the installed version as a string. `installed_version` reads those, so a
formula upgrade with the replaced keg kept verifies the target and a rollback verifies the
previous version.

## Risks / Trade-offs

- A rollback removes the newer keg with `--ignore-dependencies`; dependencies only the newer
  version installed stay on the host, as the plan notes.
- `brew link` can fail or warn when another formula owns a conflicting link; apply stops at
  that failure and records the command's output.
- An existing receipt written before this Change has `command` instead of `commands`; rollback
  reads only the fields it needs, so it still plans uv, npm and mise rollbacks.
- `brew info --json=v2` is heavier than `brew list --versions`; it runs once per action verify.

## Migration Plan

Land through ETHOS, publish to GitHub, reinstall the installed `toolchain` uv tool from the
accepted checkout. The next real formula upgrade through `toolchain plan` and `toolchain apply`
exercises the kept-keg verify; a rollback through `toolchain plan rollback` stays unverified on
this host until a receipt exists, and the guide's Not verified list says so.
