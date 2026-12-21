# Change: go-and-taps

## Why

Phase 3 brings the remaining channels under `toolchain plan` and `apply`. Homebrew formulae and
casks and pnpm globals are done (DR-0005, DR-0006, DR-0007); the Go tools the catalog declares
are read-only today, and the phase 3 design keeps taps reconcile-only until an install or
uninstall verb exists (D6). This Change adds Go tools to plan, apply and rollback and records
that a tap is not a plan target.

## What Changes

- Go channel helpers: the install folder from `go env`, the installed module and version from
  `go version -m <binary>`, the module proxy's `@latest` version and time from `go env GOPROXY`,
  and the `go install` command.
- `toolchain plan upgrade go:<name>` and a plan with no target cover outdated declared Go
  tools: one action per outdated tool, from the installed version to the proxy's latest
  version, with its publish time and OSV Go advisories.
- Apply verifies the installed version from the binary's build info. Rollback reinstalls the
  receipt's previous version.
- A `tap:<name>` target stays refused: taps remain reconcile-only and the design record says
  why.
- `docs/decisions/dr-0008-go-tools-and-taps.md`, `README.md`, `docs/architecture/product.md`,
  `docs/guides/upgrade.md`, `AGENTS.md` and `CHANGELOG.md` describe the Go channel and that taps
  stay reconcile-only.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `plan-and-apply`: Go tools plan, apply and roll back; a tap is not a plan target.

## Impact

- `src/toolchain_management/channels/go.py`, `plan.py`, `plan_upgrade.py`, `plan_rollback.py`,
  `apply.py`, `advisories.py`; tests under `tests/`.
- `docs/decisions/dr-0008-go-tools-and-taps.md`, `docs/decisions/README.md`, `README.md`,
  `docs/architecture/product.md`, `docs/guides/upgrade.md`, `AGENTS.md` and `CHANGELOG.md`.
- No host software changes: the catalog's one Go tool is up to date and no plan or apply runs on
  this host in this Change. Taps stay as they are.
- Standard library only; the module proxy is read with the existing fetcher.
