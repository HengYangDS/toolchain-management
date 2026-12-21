## ADDED Requirements

### Requirement: pnpm plans one action per outdated declared global

`toolchain plan upgrade` SHALL accept `pnpm:<name>` targets and, with no target, plan every
outdated declared pnpm global. The target SHALL be the registry's `latest` dist-tag version,
never a nightly, canary or beta tag, with its publish time. A pnpm action SHALL record the
installed version, the target, its publish time and npm-ecosystem advisories, keyed
`pnpm:<name>`. An undeclared or uninstalled global SHALL be refused.

#### Scenario: A pnpm global is outdated

- **WHEN** `toolchain plan upgrade pnpm:paperclipai` runs and the registry's `latest` tag is
  newer than the installed version
- **THEN** the plan holds one `pnpm:paperclipai` action from the installed version to the
  latest tag version, with the registry's publish time for it, and changes nothing on the host

#### Scenario: A nightly tag is newer than the latest tag

- **WHEN** the registry's nightly tag names a newer version than its latest tag
- **THEN** the plan targets the latest tag's version

#### Scenario: An undeclared pnpm global is named

- **WHEN** the target is `pnpm:<name>` and the catalog declares no pnpm entry with that name
- **THEN** the plan is refused naming the target

### Requirement: A pnpm upgrade backs up its service's data first and restarts the service

For a pnpm entry that declares a service, the upgrade action's commands SHALL run, in order:
the declared backup command when the entry declares one, the global install of the target
version from the plan's work folder, and, when the service's LaunchAgent is enabled, the
LaunchAgent restart. When the LaunchAgent is disabled the plan SHALL omit the restart and the
health read and note it. A failed backup command SHALL stop the action before the install runs.

#### Scenario: Paperclip is upgraded with its database backup

- **WHEN** a pnpm entry declares a backup command and its LaunchAgent is enabled
- **THEN** the action's commands are the backup command, the pnpm add of the target version in
  the plan's work folder, and the LaunchAgent kickstart, in that order

#### Scenario: The database backup fails

- **WHEN** the backup command exits non-zero
- **THEN** apply records the action `failed`, does not run the install or the restart, and
  exits 1

#### Scenario: The service's LaunchAgent is disabled

- **WHEN** the service's LaunchAgent is listed as disabled
- **THEN** the action holds the backup and install commands only, and the plan notes that the
  service is not restarted or health-read

### Requirement: pnpm apply verifies the installed version and the service's health

After a pnpm action's commands succeed, apply SHALL verify the installed version from pnpm's
global list and, when the action names a health URL, that the health response's version field
equals the target version. A health read that fails SHALL be retried for a bounded wait; a
response naming another version SHALL fail at once. A mismatch SHALL record `verify_failed` and
exit 1.

#### Scenario: The service still reports the old version

- **WHEN** the health response reports a version other than the target
- **THEN** the action is recorded `verify_failed` and apply exits 1

#### Scenario: The service is still starting

- **WHEN** the health read fails while the restarted service starts and then reports the
  target version
- **THEN** verification passes and the action is recorded `ok`

### Requirement: A pnpm rollback reinstalls the previous version and names the database backup

`toolchain plan rollback <receipt>` SHALL plan, for each pnpm action that ran, one rollback
action that reinstalls the receipt's previous version from the plan's work folder, restarts
the service when its LaunchAgent is enabled, and verifies the installed and health versions.
The plan SHALL name the database backup file the receipt's backup run reported, or note none,
and that restoring it stays manual.

#### Scenario: A pnpm upgrade is rolled back

- **WHEN** `toolchain plan rollback` names a receipt whose pnpm action ran with a backup
- **THEN** the plan holds one `pnpm:<name>` rollback action that reinstalls the previous
  version and restarts the service, with a note naming the backup file

#### Scenario: The receipt records no backup file

- **WHEN** the backup run's output names no backup file
- **THEN** the rollback plan still plans the reinstall and notes that the receipt records no
  backup file
