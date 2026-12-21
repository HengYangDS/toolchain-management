## MODIFIED Requirements

### Requirement: Homebrew apply verifies the installed version and the bundles

After a Homebrew action's commands succeed, apply SHALL verify the newest installed version:
for a formula, the last entry of `brew info --json=v2 --formula <name>`'s `installed` list;
for a cask, `brew info --json=v2 --cask <token>`'s `installed` version. For a cask action it
SHALL also verify that every bundle the action names exists as a directory. A mismatch SHALL
record `verify_failed` and exit 1.

#### Scenario: A cask upgrade left no app bundle

- **WHEN** a cask's upgrade command exits 0 but one of its bundles does not exist
- **THEN** the action's verification fails, the receipt records `verify_failed` and apply exits 1

#### Scenario: A formula upgrade kept the replaced keg

- **WHEN** a formula's upgrade command exits 0 and Homebrew lists both the target keg and the
  replaced keg
- **THEN** verification reads the newest installed version, finds the target version, and
  records the action `ok`

## REMOVED Requirements

### Requirement: Homebrew rollback is not offered

**Reason**: The formula rollback rehearsal passed on this host on 2026-12-20 with the replaced
keg kept, so a formula rollback is offered while that keg exists; a cask rollback stays not
offered under its own requirement.

**Migration**: A receipt holding a formula action now plans a rollback while the recorded
replaced keg exists and is refused naming the keg when it is gone; a cask action is still
refused naming the reason. A formula upgrade action's note says rollback is offered while the
replaced keg stays in the Cellar.

## ADDED Requirements

### Requirement: Homebrew formula rollback replays the kept keg

`toolchain plan rollback <receipt>` SHALL plan, for each formula action that ran and whose
recorded replaced keg exists, one rollback action from the receipt's target version to its
previous version that runs `brew uninstall --ignore-dependencies --formula <name>` and then
`brew link <name>`. It SHALL refuse, naming the keg path and the reason, when the replaced keg
is missing or the receipt records none, and refuse a cask action naming the reason.

#### Scenario: A formula upgrade is rolled back with its kept keg

- **WHEN** `toolchain plan rollback` names a receipt whose formula action ran and whose recorded
  replaced keg exists
- **THEN** the plan holds one `formula:<name>` rollback action with the uninstall command, the
  link command, the previous version as target, and both kegs as in-use paths

#### Scenario: The replaced keg was cleaned up

- **WHEN** the receipt's recorded replaced keg does not exist
- **THEN** the command exits 2 naming the keg path and that Homebrew rollback needs the kept keg

#### Scenario: A receipt with a cask action is rolled back

- **WHEN** `toolchain plan rollback` names a receipt that ran a `cask:` action
- **THEN** the command exits 2 naming the cask and that Homebrew keeps no previous copy of its
  app bundle

### Requirement: A formula rollback verifies the previous version and notes what stays

After a formula rollback's commands succeed, apply SHALL verify that the newest installed
version is the receipt's previous version. A formula upgrade action SHALL record rollback as
offered while the replaced keg stays in the Cellar, and the rollback plan SHALL note that
dependencies installed for the newer version stay installed.

#### Scenario: The rollback left the new keg installed

- **WHEN** the rollback's commands exit 0 but the newest installed version is still the newer one
- **THEN** the action is recorded `verify_failed` and apply exits 1

#### Scenario: A formula upgrade is planned

- **WHEN** a formula is planned for upgrade
- **THEN** its action records rollback as offered with a note that the replaced keg must stay
