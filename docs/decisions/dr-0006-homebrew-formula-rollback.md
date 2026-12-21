---
subject: toolchain-management:decision:homebrew-formula-rollback
role: decision
state: canonical
decision_id: DR-0006
decision_status: accepted
date: 2026-12-21
relations:
  current_owner: ../architecture/product.md
  constrained_by: dr-0003-governed-product.md
  updates: dr-0005-homebrew-plan-apply.md
---

# DR-0006: Homebrew Formula Rollback and Multi-Command Actions

Purpose: preserve how phase 3 offers Homebrew formula rollback after its rehearsal, why a cask
rollback stays unoffered, why a plan action carries a list of commands, and how Homebrew verify
reads the installed version.

## Context

DR-0005 put Homebrew formulae and casks under the plan-and-apply contract and withheld rollback
until task 7.2 rehearsed it and the guide's rollback table recorded the native command. The
rehearsal ran on this host on 2026-12-20 (`~/projects/handoffs/2026-12-20-host-upgrade/README.md`,
Task 7.2): Homebrew's upgrade of libngtcp2 with its cleanup suppressed kept the 1.26.0 keg
beside the 1.27.0 keg; Homebrew's uninstall of the formula ignoring dependencies removed the
1.27.0 keg and left the 1.26.0 keg unlinked; Homebrew's link of the formula linked it again.
The bottle-install path without the old keg was not rehearsed.

The rehearsal also showed that Homebrew's list of installed versions prints kegs in directory
order (the 1.27.0 keg before the 1.26.0 keg), while the verify read took the last token as the
installed version, so a successful formula upgrade with the replaced keg kept would have been
recorded `verify_failed`.

## Decision

- A plan action carries `commands`, a list of commands run in order without a shell. Apply runs
  them in order, records each run's command, start time, seconds, exit code, stdout and stderr
  under the receipt action's `runs`, stops the action at the first non-zero exit, and verifies
  the channel after the last command. A single-command action holds one entry.
- The rollback planner plans a formula rollback while the receipt's recorded replaced keg still
  exists: Homebrew's uninstall of the formula ignoring dependencies, then Homebrew's link
  of it, from the receipt's target version to its previous version, verified against the
  previous version. The plan notes that dependencies installed for the newer version stay
  installed. It refuses, naming the keg path, when the replaced keg is gone or the receipt
  records none.
- A cask rollback stays not offered: Homebrew keeps no previous copy of a cask's app bundle. A
  formula upgrade action records rollback as offered while the replaced keg stays in the
  Cellar, and a cask action as not offered. A failed batch's report names the rollback plan and
  the replaced kegs a formula rollback needs, and the cask refusal for casks that ran.
- Homebrew verify reads the newest installed version from Homebrew's JSON v2 info: the last
  entry of a formula's `installed` list, which Homebrew sorts by version, or a cask's `installed`
  string.

## Alternatives Rejected

- A second command field beside `command`: two shapes for one action, and the receipt would
  record the second command outside the first's output and timing.
- A shell one-liner chaining uninstall and link: the product runs argv lists, and a shell would
  hide which command failed.
- Offering rollback by reinstalling a bottle fetched from ghcr: not rehearsed on this host.
- Offering a cask rollback from a saved copy of the app bundle: Homebrew does not keep one, and
  saving and restoring bundles has not been rehearsed.

## Consequences and Boundary

- Homebrew formula rollback is offered only while the replaced keg exists; Homebrew's cleanup
  removes it and the rollback plan then refuses naming the keg.
- A rollback removes the newer keg with `--ignore-dependencies`; dependencies only the newer
  version installed stay on the host.
- The `in-use` gate probes both kegs of a formula rollback; the other acknowledged gates judge
  upgrades only.
- Plans written before this Change carry `command` and re-plan as stale; receipts written
  before it still roll back uv, npm and mise actions.
- pnpm, Go and taps, mas and the guide rewrite stay for later Changes of phase 3.

## Evidence and Revisit

Decided by the repository's owner on 2026-12-21 with the approval of the phase 3 design and the
rehearsal of 2026-12-20. The OpenSpec Change `homebrew-rollback` carries it. Revisit when a
cask rollback can keep the previous bundle, or when a channel's rollback needs a command that
is not a native argv list.
