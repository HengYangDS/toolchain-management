# plan-and-apply Specification

## Purpose

The plan, apply and rollback verbs for the host's package-manager channels: what a plan binds
by its digest, which gates guard an apply, what a receipt keeps, and how each channel's
rollback is verified. An apply changes host software only after the owner has seen that plan
and said yes.

## Requirements

### Requirement: Homebrew plans name one item per action

`toolchain plan upgrade` SHALL accept `formula:<name>` and `cask:<token>` targets and, with no
target, plan every outdated declared formula and cask. Each Homebrew item SHALL be one action,
`brew upgrade --formula <name>` or `brew upgrade --cask <token>`, keyed `formula:<name>` or
`cask:<token>`. A pinned formula SHALL be refused when named and skipped in a whole-channel
plan; an undeclared target SHALL be refused.

#### Scenario: One declared formula is outdated

- **WHEN** `toolchain plan upgrade formula:jq` runs and Homebrew reports `jq` older than its
  latest version
- **THEN** the plan holds one `formula:jq` action from the installed to the newest version, with
  `brew upgrade --formula jq` as its command, and changes nothing on the host

#### Scenario: A pinned formula is named

- **WHEN** the target formula is pinned in Homebrew
- **THEN** the plan is refused naming the pin

#### Scenario: An undeclared cask is named

- **WHEN** the target is `cask:<token>` and the catalog declares no cask with that name
- **THEN** the plan is refused naming the target

### Requirement: A cask action names its bundles and a formula action its keg

A cask action SHALL record the `/Applications` bundles its cask owns: every
`/Applications/<X>.app` path its Homebrew artifacts name, an `app` artifact without a target,
and the bundles its catalog entry declares in `apps`. A formula action SHALL record the Cellar
keg path it replaces (`<brew --cellar>/<short name>/<installed version>`) in its before state.

#### Scenario: A cask with an app artifact

- **WHEN** a planned cask's artifacts hold an `app` artifact naming `Example.app`
- **THEN** its action records `/Applications/Example.app` as one of its bundles

#### Scenario: A formula is planned

- **WHEN** a declared formula is planned for upgrade
- **THEN** its action's before state names the installed version and its keg path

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

### Requirement: The in-use gate probes a formula's keg

The `in-use` gate SHALL refuse a formula action, unless `--ack in-use` is given, when `pgrep -f`
matches the action's keg path or `lsof -nP -d txt` lists a process with a loaded text file under
it, naming the pids. The `hold`, `age`, `proof-bound` and `coordinate` gates SHALL judge a
Homebrew action by its key as they judge any other action.

#### Scenario: A process loaded a binary from the keg

- **WHEN** `lsof` lists a process whose text file is under the planned formula's keg
- **THEN** the `in-use` gate lists the pid and refuses unless `--ack in-use` is given

### Requirement: The app-running gate refuses a running cask app

The `app-running` gate SHALL refuse a cask action without acknowledgement when `pgrep -f` matches
a process whose command line contains `<bundle>/Contents/` for any bundle the action names,
naming the pids.

#### Scenario: A cask app is running

- **WHEN** the app of a planned cask is running at apply time
- **THEN** the `app-running` gate refuses the batch, names the pid, and apply exits 1 without a
  receipt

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
