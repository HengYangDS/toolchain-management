## Why

Phase 2 gave `plan` and `apply` to uv, npm and mise. Homebrew formulae and casks, the two
largest channels on this host (239 formulae and 92 casks declared on 2026-12-20), still change
only by hand, and the rules that guard a Homebrew upgrade (the release age, holds, a running
cask app, a process running from the keg, a running host-admission ticket) live in prose. The
owner's own shell ran a `brew upgrade` batch on 2026-12-20 13:29 that no receipt records.

`toolchain status` lists the unmanaged sources `policy.toml` declares, but not what is installed
outside every channel: `/Applications` apps no cask or App Store entry owns, and PATH
executables outside the channels' prefixes. An unmanaged source is noticed only when someone
remembers to look.

## What Changes

- `toolchain plan upgrade` accepts `formula:<name>` and `cask:<token>` targets and, with no
  target, plans every outdated declared formula and cask beside uv, npm and mise. One action per
  item: `brew upgrade --formula <name>` or `brew upgrade --cask <token>`, run with Homebrew's
  no-prompt settings and `HOMEBREW_NO_INSTALL_CLEANUP=1`. A cask action names the
  `/Applications` bundles its cask's artifacts declare, and a formula action records the Cellar
  keg it replaces.
- `toolchain apply` verifies a formula or cask action by reading the installed version back; the
  `in-use` gate probes a formula's keg with `lsof -nP -d txt` and a cask's running app and helper
  processes with `pgrep -f`, the cask probe refusing automatically. The existing `hold`, `age`,
  `proof-bound` and `coordinate` gates apply to `formula:` keys; the `cask:*` checks run after a
  cask batch.
- Homebrew rollback is not offered: the plan says so, the receipt records the old keg path, and
  `plan rollback` refuses a receipt holding a Homebrew action with the reason. The Change carries
  the rehearsal task that records the native command before rollback is offered.
- `toolchain status` (and `--json`) adds read-only ownership discovery: the `/Applications` apps
  that no declared cask's artifacts or `apps` claim, no App Store receipt and no `[[unmanaged]]`
  entry claims, and the PATH executables outside the channels' prefixes, each with its path and
  resolved owner candidate. The command exits 1 while anything is unclaimed.
- `policy.toml`'s `[[unmanaged]]` entries and `tools.toml`'s cask entries accept `apps` (bundle
  paths under `/Applications`) and `paths` (path prefixes the entry claims).
- `catalog/tools.toml` declares the installed casks `reconcile` reports as undeclared
  (`android-studio`, `craft-anything`, `multipass`), claims the bundles and paths their cask
  artifacts do not name, and `catalog/policy.toml` claims the apps and paths the first discovery
  run lists.
- `docs/architecture/product.md`, `docs/guides/upgrade.md`, `README.md`, `AGENTS.md`,
  `CHANGELOG.md` and a new decision record describe the Homebrew contract and the discovery.

## Capabilities

### New Capabilities

- `ownership-discovery`: what `toolchain status` computes read-only about software no channel
  and no declared unmanaged entry claims, how a claim is resolved, and what the report names.

### Modified Capabilities

- `plan-and-apply`: `plan`, `apply`, verify, gates and rollback for the formula and cask
  channels, the running-cask-app refusal and the lsof keg probe.
- `toolchain-command`: `status` reports unclaimed software and exits 1 while any is unclaimed;
  `plan upgrade` names the formula and cask targets.
- `host-catalog`: cask entries and `[[unmanaged]]` entries declare the `apps` and `paths` they
  claim; validation refuses malformed claims.

## Impact

- Host software: the product can change Homebrew formulae and casks through the plan-and-yes path;
  read-only verbs still change nothing.
- Host state: receipts of Homebrew batches live under `execution.state_dir` as before and record
  the replaced keg path.
- No new dependency; the package stays standard-library only.
