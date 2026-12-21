# Change: mas-upgrade

## Why

Phase 3 brings the remaining channels under `toolchain plan` and `apply`. Go tools and taps
are done (DR-0008); the App Store apps the catalog declares are read-only today. The phase 3
design (D6) makes mas one thin channel: `mas upgrade <id>` only while the app is not running,
a refusal while Spotlight indexing is off, and no rollback because the App Store keeps one
version.

## What Changes

- mas channel helpers: the installed apps and their versions from the mas list's JSON output,
  the pending updates and their new versions from the mas outdated JSON output, the Spotlight
  indexing state, and the upgrade command.
- `toolchain plan upgrade mas:<name>` and a plan with no target cover outdated declared App
  Store apps: one action per outdated app, from the installed version to the new version
  mas reports, with the app bundle as its running-app check.
- Apply verifies the installed version from the app list. No rollback is offered: a rollback
  request for a mas action is refused and a failed action's report says the App Store keeps no
  previous version.
- `docs/decisions/dr-0009-mas-upgrade.md`, `README.md`, `docs/architecture/product.md`,
  `docs/guides/upgrade.md`, `AGENTS.md` and `CHANGELOG.md` describe the mas channel.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `plan-and-apply`: App Store apps plan and apply, with no rollback.

## Impact

- `src/toolchain_management/channels/mas.py`, `plan.py`, `plan_upgrade.py`, `plan_rollback.py`,
  `apply.py`; tests under `tests/`.
- `docs/decisions/dr-0009-mas-upgrade.md`, `docs/decisions/README.md`, `README.md`,
  `docs/architecture/product.md`, `docs/guides/upgrade.md`, `AGENTS.md`, `CHANGELOG.md`.
- No host software changes in this Change: no plan or apply runs on this host; the tests use
  fake runners. Standard library only.
