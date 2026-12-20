## Context

See `proposal.md` for why. The phase 3 design approved by the owner on 2026-12-20
(`~/projects/handoffs/2026-12-20-toolchain-phase3/design.md`, D1–D8) gives Homebrew formulae and
casks the phase 2 plan-and-apply contract and adds read-only ownership discovery to `status`.
This Change is phase 3 Change 1; pnpm, Go and taps, mas and the guide rewrite follow in their own
Changes and lanes.

The phase 2 contract this Change reuses: a plan is bound to its digest, apply re-plans and
refuses a stale plan, gates refuse the whole batch before the first action, a receipt holds the
before state, each action is verified, checks run after the batch, and apply never rolls back by
itself (DR-0004).

## Goals / Non-Goals

**Goals:**

- Plan, apply, verify and gate Homebrew formulae and casks through the product, one item per
  action, with every host decision read from `catalog/`.
- A real Homebrew batch runs through the product on this host (the phase 3 exit).
- `toolchain status` reports what no channel and no declared unmanaged entry claims, and exits 1
  while anything is unclaimed.

**Non-Goals:**

- Offering a Homebrew rollback before its rehearsal on this host (D4); the rehearsal is a task,
  not code offered ahead of it.
- Install and uninstall as verbs; self-updating casks (Claude, Chrome, Ollama, Setapp, Trae) stay
  with their own updaters, and `brew outdated` without `--greedy` already leaves them out.
- pnpm, Go, taps, mas and the guide rewrite (later Changes of phase 3).
- Removing or moving anything discovery lists; the first list is a to-do for the catalog or
  `[[unmanaged]]`.

## Decisions

### D1. One Homebrew item per action

`formula:<name>` is `brew upgrade --formula <name>` and `cask:<token>` is
`brew upgrade --cask <token>`, each run by apply with `HOMEBREW_NO_AUTO_UPDATE=1`,
`HOMEBREW_NO_ENV_HINTS=1` and `HOMEBREW_NO_INSTALL_CLEANUP=1` added to the native no-prompt
settings. One name per action keeps the receipt, the read-back and stop-on-first-failure per
item. The catalog name is the action's name and key (`can1357/tap/omp` stays qualified), so
`policy.toml` keys such as `formula:mise` match unchanged. A Homebrew-pinned formula is a hold:
an explicit target is refused naming the pin, and a whole-channel plan skips it.

### D2. A cask action names its bundles; a formula action names its keg

A cask's `/Applications` bundles come from `brew info --json=v2 --cask <token>`'s `artifacts`:
every `/Applications/<X>.app` path mentioned in them, plus an `app` artifact without a target,
plus the cask entry's declared `apps` for bundles a package cask installs without naming them
(for example the Karabiner helper apps and Windows App). A formula's keg is
`<brew --cellar>/<short name>/<installed version>`, recorded in the action's before state so a
later cleanup is known. The publish time stays what the census reads: the merge time of the
newest commit to the formula or cask file, or its commit time.

### D3. Gates reuse phase 2's names; the cask probe is automatic

The order becomes actor, memory, hold, follows, age, in-use, app-running, proof-bound,
coordinate. `in-use` keeps its acknowledgement and gains the keg probe: `pgrep -f` on the keg
path and `lsof -nP -d txt` listing processes whose loaded text files lie under the keg.
`app-running` is new and automatic, never acknowledged: `pgrep -f` on
`/Applications/<App>.app/Contents/` for each bundle of a cask action refuses the batch, covering
the app and its helpers (the 2026-12-14 Ollama case). `hold`, `age`, `proof-bound` and
`coordinate` read the catalog entry and the action key as before; the `cask:*` `[[checks]]`
entry already matches cask keys.

### D4. Verify reads the installed version back

A formula action verifies that `brew list --versions --formula <name>` names the target version
as its last version; a cask action verifies `brew list --versions --cask <token>` the same way
and that every bundle the cask declares exists under `/Applications`.

### D5. Homebrew rollback is not offered until it is rehearsed

Homebrew has no native downgrade. The plan's notes say "no rollback offered: Homebrew rollback
is not rehearsed on this host", the receipt keeps the old keg path, and `plan rollback` refuses a
receipt holding a formula or cask action, naming the keg when one was recorded. The Change's
task 7.4 rehearses one formula rollback on this host after the first real batch and records the
native command in the guide's rollback table; rollback is offered only by a later Change once
that passes.

### D6. Ownership discovery is read-only and positive

`ownership.py` reads `/Applications/*.app` and the directories on `PATH`. A claim is one of:

- a declared cask: `/Applications/<X>.app` paths and other absolute paths in its `artifacts`,
  its declared `apps` and `paths`, matched as path prefixes;
- the App Store: an app bundle with `Contents/_MASReceipt`;
- an `[[unmanaged]]` entry's `apps` and `paths`, `~/` resolved against home.

Channel prefixes are read from the tools at run time: `brew --prefix`, `mise doctor --json`
(data and shims), `uv tool dir --bin`, `pnpm bin -g`, `go env GOBIN GOPATH`, and the npm prefix
when it is not already under another prefix. macOS system directories (`/bin`, `/sbin`,
`/usr/bin`, `/usr/sbin`, `/System`, `/Library/Apple`) are platform paths, not host decisions.
An executable outside every prefix and system directory is resolved through its symlink chain
to its real path. When that path lies under a claim (a claimed `/Applications/<X>.app` bundle or
a declared claim path) the executable is claimed and not reported; otherwise it is reported
with its path, its resolved path and the unclaimed app bundle containing it as its owner
candidate, if any. Only unclaimed apps and executables are reported; a claim source that cannot
be read records an error instead of calling everything unclaimed. Nothing is removed or changed.

### D7. The first discovery run fills the catalog

The first run on this host lists 13 apps and 4 executables. Three apps are installed casks that
`reconcile` already reports as undeclared (`android-studio`, `craft-anything`, `multipass`):
they are declared in `tools.toml`. Bundles and paths a declared cask owns but its artifacts do
not name are declared as `apps` or `paths` on that cask entry; the rest is declared in
`[[unmanaged]]` with its owner. After the Change the host reports nothing unclaimed.

## Risks / Trade-offs

- `lsof -nP -d txt` lists every process's text files and is slower than `pgrep -f`; it runs only
  for formula actions and only at apply.
- `pgrep -f` on `/Applications/<App>.app/Contents/` can match a shell or editor that mentions the
  path, refusing the batch; the message names the pid so the session can see what matched. It is
  not acknowledged by design (D3).
- A cask whose artifacts name no `/Applications` bundle and whose entry declares no `apps` has no
  `app-running` probe; its upgrade is still gated by `age`, `hold` and the `cask:*` checks.
- Homebrew rollback is not available through the product until task 7.4 passes; a failed batch
  says what the old keg path was.
- Discovery reads Homebrew's cask metadata for every declared cask on each `status`; a Homebrew
  failure reports the discovery as unread rather than claiming everything.

## Migration Plan

Land through ETHOS, publish to GitHub, reinstall the installed `toolchain` uv tool from the
accepted checkout, then run the first real Homebrew batch through `plan` and `apply` after the
owner's yes, and rehearse the formula rollback (task 7.4).
