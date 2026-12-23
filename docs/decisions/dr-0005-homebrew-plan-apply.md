---
subject: toolchain-management:decision:homebrew-plan-apply
role: decision
state: canonical
decision_id: DR-0005
decision_status: accepted
date: 2026-12-20
relations:
  current_owner: ../architecture/product.md
  constrained_by: dr-0003-governed-product.md
  updates: dr-0004-plan-and-apply.md
---

# DR-0005: Homebrew Formulae and Casks Plan, Apply and Ownership Discovery

Purpose: preserve how phase 3 brings Homebrew formulae and casks under the plan-and-apply
contract, why Homebrew rollback is not offered yet, and what the status report names as
unclaimed.

## Context

DR-0004 fixed the plan-and-apply contract for uv, npm and mise. On 2026-12-20 the owner upgraded
four Homebrew items by hand with no receipt, and the status report could name only the declared
owners, not the apps and PATH executables that nothing claims. The phase 3 design of 2026-12-20
(`~/projects/handoffs/2026-12-20-toolchain-phase3/design.md`) gives Homebrew the same contract
and adds read-only ownership discovery to `status`; this Change is its first.

## Decision

- One Homebrew item is one action: `formula:<name>` runs Homebrew's upgrade of that formula and
  `cask:<token>` Homebrew's upgrade of that cask, each with the native no-prompt settings and
  `HOMEBREW_NO_AUTO_UPDATE=1`, `HOMEBREW_NO_ENV_HINTS=1` and `HOMEBREW_NO_INSTALL_CLEANUP=1`. A
  formula pinned by Homebrew is a hold: an explicit target is refused naming the pin, and a
  whole-channel plan skips it.
- The publish time of an item is when the newest commit to its file, as of `tap_git_head`, reached
  the tap. `tap_git_head` is the tap commit Homebrew's metadata names, so a version that arrives
  later does not move the time. A bottle rebuild of the same version does, which makes the version
  look younger, never older (Change `plan-scope`, 2026-12-23).
- A cask action names its `/Applications` bundles, read from Homebrew's cask info and the
  cask entry's `apps`; a formula action names its keg under Homebrew's cellar. Verify reads the
  installed version back and, for a cask, checks each bundle exists.
- The gates are actor, memory, hold, follows, age, in-use, app-running, proof-bound and
  coordinate. `in-use` gains the keg probe (a process command line naming the keg, and open
  text files under it). `app-running` is automatic and never acknowledged: a process that
  runs a program or script under `/Applications/<App>.app/Contents/` for any bundle refuses the
  batch, covering helper processes. Until
  2026-12-24 any mention of the path in a command line did (Change `plan-says-why`).
- Homebrew rollback is not offered. Homebrew has no native downgrade; the plan says so, the
  receipt keeps the old keg path, and the rollback planner refuses a receipt holding a formula or
  cask action, naming the keg. Rollback is offered only by a later Change after the rehearsal
  (task 7.2) passes and the guide's rollback table records the native command.
- Ownership discovery is read-only. It lists `/Applications` app bundles claimed by no declared
  cask's artifacts, `apps` or `paths`, no App Store receipt and no `[[unmanaged]]` entry, and
  PATH executables outside the channel prefixes and system directories whose resolved path no
  claim covers. A claim source that cannot be read is reported as an error, not called
  unclaimed. `status` exits 1 while anything is unclaimed or unread, and the first run's list
  is a to-do for the catalog or `[[unmanaged]]`.

## Alternatives Rejected

- A batch action for all outdated formulae: it loses the receipt, the read-back and
  stop-on-first-failure per item.
- Offering a rollback by reinstalling the previous bottle: the bottle may be gone after a
  cleanup, and the command has not been rehearsed on this host.
- Calling an unread Homebrew query "nothing unclaimed": a failure would read as a clean host.
- Treating a symlink into a declared app as unclaimed: the app's cask already owns it.

## Consequences and Boundary

- Homebrew is the first channel whose rollback the product refuses; a failed batch names the
  old keg instead of a rollback plan.
- The `app-running` probe also matches an editor or shell command whose first argument is a file in
  the bundle, and is not acknowledged by design; the refusal names the pid. It does not see a
  process of another user that was started under a bare name, or a script whose interpreter takes an
  option with a separate value before it.
- A cask whose artifacts name no `/Applications` bundle and whose entry declares no `apps` has
  no `app-running` probe.
- pnpm, Go and taps, mas and the guide rewrite stay for later Changes of phase 3.

## Evidence and Revisit

Decided by the repository's owner on 2026-12-20 with the approval of the phase 3 design. The
OpenSpec Change `homebrew-plan-apply` carries it. The rehearsal passed on 2026-12-20
(`libngtcp2` 1.26.0 -> 1.27.0 -> 1.26.0, old keg kept), so a later Change offers Homebrew
rollback; revisit when a channel needs a gate that cannot reuse this order.
