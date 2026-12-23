## MODIFIED Requirements

### Requirement: mas plans one action per outdated declared App Store app

`toolchain plan upgrade` SHALL accept `mas:<name>` targets and, with no target, plan every
outdated declared App Store app from the installed version to the new version the mas
outdated list reports. The plan SHALL be refused while Spotlight indexing is disabled or
unreadable, for an undeclared or uninstalled app, and for an app whose path mas does not name,
and it SHALL note that no rollback is offered.

#### Scenario: An App Store app is outdated

- **WHEN** `toolchain plan upgrade mas:<name>` runs and the mas outdated list names the app
  with a new version
- **THEN** the plan holds one action from the installed version to the new version whose
  command is `mas upgrade <id>` and whose bundle is the app path mas reported

#### Scenario: Spotlight indexing is disabled

- **WHEN** `mdutil -s /` reports indexing disabled
- **THEN** the plan is refused and names Spotlight indexing

#### Scenario: An App Store app is up to date

- **WHEN** the mas outdated list does not name the declared app
- **THEN** the plan holds no action for it

#### Scenario: mas names no path for an outdated app

- **WHEN** the installed list holds the outdated app without a path
- **THEN** the plan is refused and names the missing path

## REMOVED Requirements

### Requirement: mas apply verifies the installed version and refuses a rollback

**Reason**: The mas list can give no version for an app whose bundle was just replaced, so it
cannot confirm an upgrade that has just finished.

**Migration**: The requirement "mas apply verifies the app bundle's version and refuses a rollback"
replaces it; the refusal of a rollback is unchanged.

## ADDED Requirements

### Requirement: mas apply verifies the app bundle's version and refuses a rollback

After a mas action's commands succeed, apply SHALL verify the version in the `Info.plist` of the
app bundle the plan recorded, and record `verify_failed` on a mismatch or an unreadable bundle.
`toolchain plan rollback` SHALL refuse a receipt holding a mas action, because the App Store keeps
no previous version, and a failed action's report SHALL say no rollback is offered.

#### Scenario: A mas upgrade is verified

- **WHEN** `mas upgrade <id>` succeeded and the bundle holds the new version
- **THEN** the action is recorded `ok`, also while the mas app list omits the app

#### Scenario: The bundle still holds the old version

- **WHEN** the bundle holds a version other than the new version
- **THEN** the action is recorded `verify_failed` and apply exits 1

#### Scenario: The bundle cannot be read

- **WHEN** the bundle's `Info.plist` is missing or malformed
- **THEN** the action is recorded `verify_failed` and the receipt is closed

#### Scenario: A mas receipt is rolled back

- **WHEN** `toolchain plan rollback` names a receipt whose mas action ran
- **THEN** the plan is refused naming the absence of a rollback
