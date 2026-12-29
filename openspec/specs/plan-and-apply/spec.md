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

The `app-running` gate SHALL refuse a cask action without acknowledgement, naming the pids, when for
any bundle the action names a process runs a program under `<bundle>/Contents/`, or was started with
a script there right after its interpreter and the interpreter's options. It SHALL
use `pgrep -a -f` and `lsof -nP -d txt` and SHALL refuse when either fails. A process that names the
bundle only in a later argument SHALL NOT refuse it.

#### Scenario: A cask app is running

- **WHEN** the app of a planned cask is running at apply time
- **THEN** the `app-running` gate refuses the batch, names the pid, and apply exits 1 without a
  receipt

#### Scenario: A system service keeps a file of a closed app loaded

- **WHEN** the app has quit and a notification service has a file of its bundle loaded
- **THEN** the `app-running` gate passes

#### Scenario: A process outside the bundle names it

- **WHEN** the app has quit and a process that runs from another path has the bundle's path in a
  later argument
- **THEN** the `app-running` gate passes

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

### Requirement: Go tools plan one action per outdated declared tool

`toolchain plan upgrade` SHALL accept `go:<name>` targets and, with no target, plan every
outdated declared Go tool from the module proxy's `@latest` version of the module the installed
binary records, with its publish time and OSV Go advisories. An undeclared, uninstalled or
development-build tool, an unreadable proxy answer and a `tap:<name>` target SHALL be refused.

#### Scenario: A Go tool is outdated

- **WHEN** `toolchain plan upgrade go:github.com/Hyaxia/blogwatcher/cmd/blogwatcher` runs and
  the module proxy's latest version is newer than the binary's recorded version
- **THEN** the plan holds one action from the installed version to the proxy's latest version,
  with its publish time, and changes nothing on the host

#### Scenario: A Go tool is up to date

- **WHEN** the proxy's latest version equals the binary's recorded version
- **THEN** the plan holds no action for it

#### Scenario: A tap is named as a target

- **WHEN** the target is `tap:steipete/tap`
- **THEN** the plan is refused naming the unsupported channel, because taps stay reconcile-only

### Requirement: Go apply verifies the installed binary and rollback reinstalls the previous version

After a Go action's commands succeed, apply SHALL verify the installed version from the
binary's build info and record `verify_failed` on a mismatch. `toolchain plan rollback
<receipt>` SHALL plan, for each Go action that ran, one rollback action that reinstalls the
receipt's previous version with `go install` and verifies the recorded version.

#### Scenario: A Go upgrade is verified

- **WHEN** `go install <name>@<target>` succeeded and the binary records the target version
- **THEN** the action is recorded `ok`

#### Scenario: The binary still records the old version

- **WHEN** the binary records a version other than the target
- **THEN** the action is recorded `verify_failed` and apply exits 1

#### Scenario: A Go upgrade is rolled back

- **WHEN** `toolchain plan rollback` names a receipt whose Go action ran
- **THEN** the plan holds one rollback action that reinstalls the receipt's previous version
  and verifies it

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

### Requirement: Command output is read with replacement for invalid UTF-8 bytes

The product SHALL decode the stdout and stderr of every command it runs as UTF-8 with
replacement for bytes that are not valid UTF-8, keeping the exit code, so a gate or an action
whose command prints such bytes still reads the host instead of raising.

#### Scenario: A gate's command prints bytes that are not UTF-8

- **WHEN** `lsof -nP -d txt` prints bytes that are not valid UTF-8 while the `in-use` gate
  reads the loaded files of a formula's keg
- **THEN** the gate receives the output with those bytes replaced, names the processes loaded
  from the keg, and the apply stops or proceeds by the gate's own rule instead of raising

### Requirement: A uv upgrade targets the newest version the release-age window allows

`toolchain plan upgrade` SHALL resolve each uv tool it plans to move with the tool's requirement
unpinned (extras kept) under `--exclude-newer` at the release age, and SHALL take the resolved
version as the action's target. When the resolved version is the installed one or
an older release, the plan SHALL hold the tool at its installed version instead of failing or moving
it back.

#### Scenario: The newest version is younger than the release age

- **WHEN** `toolchain plan upgrade` runs with no target and `uv tool list --outdated` reports a
  newer version that the release-age window filters out, so `uv pip compile` resolves the
  installed version
- **THEN** the plan holds no action for that tool, the other tools are planned, and the command
  exits 0

#### Scenario: An allowed release sits between installed and newest

- **WHEN** the newest version is younger than the release age and an older version above the
  installed one passes the window
- **THEN** the action's target is that allowed version and its command installs the tool pinned
  to it

#### Scenario: The installed version is younger than the release age

- **WHEN** the installed version's PyPI upload time is within the window and the compile
  resolves an older release
- **THEN** the plan holds no action for that tool

#### Scenario: The installed version's upload time cannot be read

- **WHEN** PyPI does not answer for the installed version and the compile resolves an older
  version
- **THEN** the plan holds no action for that tool

### Requirement: A uv move carries its named packages past an exact receipt pin

When `toolchain plan upgrade` moves a uv tool or names packages with `moves_with` or
`--package`, the compile input SHALL replace an exact `==` pin on each named package with its
unpinned requirement (extras kept), the install command SHALL pin that package to the version
the compile resolved, and a carried package without a `name==<version>` line in the compile
output SHALL fail the plan with a PlanError.

#### Scenario: A with-package pinned in the receipt moves with the tool

- **WHEN** the receipt pins `beta==1.0.0` as a requirement, the catalog declares
  `moves_with = ["beta"]`, and `beta` 1.1.0 passes the release age
- **THEN** the compile input names `beta` without a pin, the closure lists `beta` 1.0.0 -> 1.1.0,
  and the install command requires `beta==1.1.0`

#### Scenario: A named package pinned by a range keeps its range

- **WHEN** the receipt requirement for a named package is a range such as `<2` rather than an
  exact pin
- **THEN** the compile input and the install command keep the requirement as written

#### Scenario: The compile output lacks a carried package's pin

- **WHEN** the compile output names a carried package without an exact `name==<version>` line
- **THEN** the plan fails with a PlanError naming that package

### Requirement: A uv install names one package and passes extra requirements with --with

`toolchain plan upgrade` and `toolchain plan rollback` SHALL pass a uv tool's own requirement
as the single package argument of `uv tool install` and every further requirement of its
receipt as `--with <requirement>`, the tool's own requirement first even when the receipt
lists another first.

#### Scenario: A receipt holds a with requirement

- **WHEN** the receipt lists `hindsight-embed==1.3.3` and `hindsight-api==1.3.3` and the plan
  upgrades or rolls back the tool
- **THEN** the install command is `uv tool install --force hindsight-embed==1.3.3 --with
hindsight-api==1.3.3 ...` and uv accepts it

#### Scenario: The tool's own requirement is not first in the receipt

- **WHEN** the receipt lists a `with` requirement before the tool's own
- **THEN** the command names the tool's own requirement first and the other with `--with`

### Requirement: A uv upgrade records the catalog follow-up it leaves

A uv upgrade action SHALL carry a `catalog_followup` naming the `spec` and the `with` list the
receipt will hold after the install when the catalog's declared requirement or `with` list
differs; `spec` is the main requirement's specifier: `==<target>` when the tool moved, the
receipt's own when only named packages moved, null when it has none. `toolchain apply` SHALL print
the follow-up and SHALL NOT write the catalog.

#### Scenario: A uv entry with no spec gains a pinned receipt

- **WHEN** the catalog declares `graphifyy` with `extras = ["mcp", "sql"]` and no `spec`, and
  the plan moves it to 0.9.132
- **THEN** the action's `catalog_followup` is `spec = "==0.9.132"` with the receipt's `with`
  list, and the apply report prints it

#### Scenario: The catalog already matches the receipt

- **WHEN** the catalog declares the same requirement and `with` list as the receipt
- **THEN** the action's `catalog_followup` is null

#### Scenario: Only named packages move

- **WHEN** the receipt's main requirement is `alpha[mcp]<2` and the plan moves only the named
  package `beta`
- **THEN** the action's `catalog_followup` has `spec = "<2"` and the report prints it

### Requirement: A uv compile that holds the tool still moves named packages

When the plan holds a tool at its installed version, for whichever reason, and the request names
`--package`s, the plan SHALL compile again from the receipt's own requirements with only the named
packages moving, and the action SHALL hold the tool at its installed version. The plan SHALL fail,
naming why the tool is held, when that compile would move the tool, and SHALL hold no action when
it changes no package.

#### Scenario: The tool waits for the window while a package is named

- **WHEN** `toolchain plan upgrade uv:alpha --package beta` runs and the compile resolves
  `alpha` to its installed version but `beta` to a newer allowed version
- **THEN** the action moves only `beta`, its install command keeps the receipt's own `alpha`
  requirement and requires `beta==<resolved>`, and the tool's version is unchanged

#### Scenario: The named package has nothing newer past the release age

- **WHEN** the window holds both `alpha` and the named package `beta`
- **THEN** the plan holds no action, so `alpha` is not reinstalled, and the report names it as held

#### Scenario: The installed tool is younger than the release age while a package is named

- **WHEN** the installed `alpha` is inside the window, so the compile resolves an older `alpha`, and
  `beta` is named
- **THEN** the plan fails and names the hold

#### Scenario: The installed upload time is unread while a package is named

- **WHEN** PyPI does not answer for the installed `alpha`, uv resolves nothing newer for it and `beta`
  has a newer allowed version
- **THEN** the action moves only `beta`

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

### Requirement: Only what a plan moves makes it stale

The digest of an upgrade plan SHALL cover the request, the catalog's bytes, the actions with the
files they save, and the paths their commands use. A plan with a formula action SHALL also cover
the names of all outdated formulae, because `brew upgrade` moves outdated dependents too. Another
version of a uv tool, npm or pnpm global, Go tool, App Store app or cask that the plan does not
move SHALL NOT change the digest.

#### Scenario: Another cask becomes outdated after the owner confirmed a plan

- **WHEN** a plan moves `cask:orca` and another cask becomes outdated before apply
- **THEN** the fresh digest equals the plan's and apply goes on to the gates

#### Scenario: Another formula becomes outdated after the owner confirmed a plan

- **WHEN** a plan moves `formula:jq` and `wget` becomes outdated before apply
- **THEN** apply reports `plan_stale` and changes nothing

#### Scenario: The target moves after the owner confirmed a plan

- **WHEN** a plan moves `formula:jq` to 1.8 and Homebrew offers 1.9 before apply
- **THEN** apply reports `plan_stale` and changes nothing

### Requirement: The report names each held uv tool and its reason

A plan report SHALL name every uv tool the plan holds at its installed version, with the reason.
The reason SHALL be kept in the plan file and SHALL NOT be part of the digest.

#### Scenario: No newer version has passed the release age

- **WHEN** uv resolves nothing newer than the installed `alpha` under the release age and the
  receipt's other requirements
- **THEN** the report prints `held uv:alpha` with that reason

#### Scenario: A held tool's named package moves

- **WHEN** the plan holds `alpha` and moves the named package `beta`
- **THEN** the report prints both the action and `held uv:alpha` with its reason

### Requirement: Plan observes the host and changes nothing

`toolchain plan upgrade [CHANNEL:NAME ...] [--package NAME]...` SHALL observe the channels the
request names, or every declared tool of every channel it covers when it names none, build the
actions, and write the plan to `<state_dir>/plans/<digest>.json`. It SHALL NOT change
host software or the catalog.

#### Scenario: An outdated npm global is planned

- **WHEN** `toolchain plan upgrade npm:oh` runs and npm reports `oh` older than its latest version
- **THEN** the plan holds one npm upgrade action from the installed version to the latest, with
  its command, its verify conditions and the paths a running process would show, and the host
  is unchanged

#### Scenario: Nothing is outdated

- **WHEN** every named tool already has its latest version
- **THEN** the plan has no actions and the command exits 0

### Requirement: A uv plan moves the tool with its pinned closure

A uv upgrade SHALL move the named tool, its `moves_with` packages and any `--package` named, and
SHALL keep every other package at its pinned version. The plan SHALL list every closure package
whose version changes, with its old and new version.

#### Scenario: A uv tool moves with its closure

- **WHEN** a uv tool is outdated and its receipt pins its closure
- **THEN** the plan's uv action lists the tool's new requirement and every closure package whose
  version changes, and its command installs the pinned tool with the resolved pins as constraints

### Requirement: A plan is bound to its digest

The plan's digest SHALL be the SHA-256 of the canonical JSON of its request, the catalog's two
file hashes, its observations and its actions; creation time and gate results SHALL NOT be part
of it. `toolchain apply` SHALL refuse a plan whose stored digest does not match its recomputed
digest, and SHALL refuse with exit 2 when `--expect-digest` does not equal the plan's digest.

#### Scenario: The plan file was edited after the owner read it

- **WHEN** an action in the plan file differs from what the digest covers
- **THEN** apply exits 2 and changes nothing

#### Scenario: The wrong digest is passed

- **WHEN** `--expect-digest` names a different digest than the plan's
- **THEN** apply exits 2 and changes nothing

### Requirement: Apply re-plans and refuses a stale plan

Before the first gate or action, `toolchain apply` SHALL re-plan the same request from a fresh
observation and SHALL refuse with status `plan_stale` and exit 1 when the fresh digest differs
from the plan's. It SHALL create no receipt in that case.

#### Scenario: A newer version appeared after the plan was shown

- **WHEN** the channel now reports a different target version than the plan holds
- **THEN** apply reports the fresh digest, changes nothing and exits 1

### Requirement: Automatic gates refuse the whole apply

Before the first action, apply SHALL refuse the batch when the actor is not listed in
`execution.actors`, when the `memory` gate refuses,
when a planned upgrade is held by its catalog entry, when a `follows` target is not among the
actions, or when an upgrade is inside the release age without an advisory or exemption and
without an acknowledgement. A refused apply SHALL exit 1, list every gate's result, and change
nothing.

#### Scenario: A release is inside the age

- **WHEN** a planned upgrade's target is younger than the release age and has no advisory or
  exemption
- **THEN** apply refuses on the `age` gate and changes nothing

#### Scenario: A held tool is planned

- **WHEN** a planned upgrade's catalog entry has `hold`
- **THEN** apply refuses on the `hold` gate and changes nothing

### Requirement: Acknowledged gates are named and recorded

The `in-use`, `proof-bound`, `coordinate` and `age` gates SHALL pass only with their
`--ack <gate>` name, and rollback actions SHALL be checked only by the `in-use` gate among the
acknowledged ones. The `age` gate SHALL pass only with `--ack age` and non-empty `--owner-words`.
Every acknowledgement and the owner's words SHALL be recorded in the receipt.

#### Scenario: A process runs from the tool's directory

- **WHEN** `pgrep` finds a process whose command line contains a path the action replaces
- **THEN** the `in-use` gate lists its pid and refuses unless `--ack in-use` is given

#### Scenario: A proof-bound tool moves while a host-admission ticket runs

- **WHEN** an action's key is in `preflight.proof_bound_tools` and the admission directory holds a
  ticket
- **THEN** the `proof-bound` gate refuses unless `--ack proof-bound` is given

#### Scenario: The owner accepts a release inside the age

- **WHEN** `--ack age --owner-words "<the owner's words>"` is passed for an upgrade inside the age
- **THEN** the gate passes and the receipt records the words

### Requirement: Apply runs one action at a time and stops at the first failure

Apply SHALL run each action's commands in order, each with a deadline, closed stdin and the
native no-prompt settings, record each command, its output, exit code and timing in the
receipt, and stop at the first failure; actions after it SHALL be recorded as `not_run`. After
all of an action's commands succeed it SHALL verify the channel's state and stop with
`verify_failed` when the state does not match the plan.

#### Scenario: An install command fails

- **WHEN** the first action's command exits non-zero
- **THEN** the receipt's status is `failed`, the remaining actions are `not_run`, the checks do
  not run, and the report names the rollback plan

#### Scenario: A command succeeds but the version did not change

- **WHEN** the command exits 0 but the installed version read back differs from the target
- **THEN** the receipt records `verify_failed` and apply exits 1

### Requirement: Every batch leaves a receipt with the before state

Apply SHALL create `<state_dir>/receipts/<id>/` holding `plan.json`, copies of the native files
the actions would replace under `before/`, and `receipt.json` with the plan digest, request,
actor, acknowledgements, owner words, gate results, each action's outcome and verification, each
check's result and the catalog follow-up. The receipt SHALL be written after each action.

#### Scenario: A receipt is read after a successful apply

- **WHEN** an apply finishes with status `ok`
- **THEN** the receipt names the actor, the digest, every action with its commands and each
  run's exit code, and each check's result

### Requirement: Post-batch checks report failure without rolling back

A `[[checks]]` entry SHALL run when any action's key matches one of its `when` patterns. An
`http` check SHALL pass when the URL answers with a 2xx status; an `unchanged` check SHALL pass
when every path has the same SHA-256 as before the first action. A failed check SHALL set the
receipt's status to `check_failed`, exit 1, and name the rollback plan; apply SHALL NOT undo the
actions by itself.

#### Scenario: A health endpoint stops answering

- **WHEN** the http check receives a non-2xx status or no answer
- **THEN** the receipt's status is `check_failed` and the report tells the session how to roll
  back

#### Scenario: A protected settings file changed

- **WHEN** an `unchanged` check's file has a different hash after the actions
- **THEN** the check fails and names the changed path

### Requirement: Catalog follow-up is reported, not written

When an action changes a value the catalog declares, such as a mise entry pinned to an exact version,
apply SHALL print the catalog edit for the session to land and SHALL NOT write the governed
repository.

#### Scenario: An exactly pinned mise tool moved

- **WHEN** a mise tool whose catalog entry names an exact version is upgraded
- **THEN** the receipt and report name the catalog entry and the new version

### Requirement: Rollback replays a receipt's before state

`toolchain plan rollback <receipt>` SHALL build rollback actions from the receipt's actions that
ran, in reverse order, using the saved before files. A uv rollback SHALL replay the saved receipt
with its constraints and options; an npm rollback SHALL install the previous version; a mise
rollback SHALL request the previous requested version, or, when that request was `latest`, the
saved installed version, because requesting `latest` again would resolve the new latest.

#### Scenario: A receipt that ran nothing has no rollback

- **WHEN** `plan rollback` names a receipt whose actions are all `not_run`
- **THEN** the command exits 2 naming the receipt

### Requirement: Each channel's rollback is verified after it runs

A uv rollback SHALL verify the installed version, the receipt and the freeze bytes. A mise
rollback SHALL verify the installed version and the global config bytes, except that a `latest`
request verifies the requested version instead.

#### Scenario: A rollback checks the host after it runs

- **WHEN** all of a rollback action's commands succeed
- **THEN** the apply verifies the installed version and the saved receipt, freeze or config
  bytes before it marks the action `ok`

### Requirement: A rollback plan notes what cannot be restored exactly

The plan SHALL note a uv receipt without constraints, because replay resolves the newest
versions of whatever its requirement does not pin, and a mise `latest` request, whose config
entry changes from `latest` to the saved version.

#### Scenario: A pinned uv tool is rolled back

- **WHEN** a receipt holds a pinned uv receipt, its constraints and its freeze
- **THEN** the rollback plan's command replays those requirements and options, and after apply
  the receipt and freeze are byte-identical to the saved files

#### Scenario: A mise tool is rolled back

- **WHEN** a receipt holds the mise global config and the previous requested version
- **THEN** the rollback runs `mise use --global <tool>@<previous requested>` and verifies the
  config bytes and the installed version

#### Scenario: A mise `latest` entry is rolled back

- **WHEN** the saved request was `latest`
- **THEN** the rollback runs `mise use --global <tool>@<saved version>`, verifies the installed
  version and the requested version, and the plan notes the config change from `latest`

### Requirement: The memory gate applies the declared limits alone

The `memory` gate SHALL pass when swap used is below `preflight.max_swap_used_gib` and the memory
pressure level equals `preflight.memory_pressure_level`, whatever the swap total is, and SHALL refuse
when either reading is outside its limit or cannot be read.

#### Scenario: macOS has shrunk the swap file

- **WHEN** 1.90 of 2.00 GiB of swap is used, the declared limit is 32 GiB and the pressure level is 1
- **THEN** the gate passes

#### Scenario: Swap used reaches the declared limit

- **WHEN** 32 of 40 GiB of swap is used and the declared limit is 32 GiB
- **THEN** the gate refuses

### Requirement: No upgrade moves a version back

An upgrade plan SHALL hold no action whose target is an older release than the installed one, for every
channel whose planner chooses the target. Versions that differ only in a pre-release or build part SHALL
NOT count as older.

#### Scenario: npm's latest is older than the installed global

- **WHEN** `hyperframes` 0.10.63 is installed and npm names 0.10.60 as its latest
- **THEN** the plan holds no action for it and the census does not list it

#### Scenario: The installed uv release was withdrawn

- **WHEN** PyPI no longer has the installed release and the compile resolves a newer one
- **THEN** the action moves the tool to the newer one

### Requirement: The report says why a named target does not move

A plan report SHALL name every target of the request that has no action, with a reason. A target
whose planner gives no reason of its own SHALL be reported as having no newer version listed by its
channel. The reasons SHALL be kept in the plan file and SHALL NOT be part of the digest. A named
npm global, formula or cask that is declared but not installed SHALL be refused.

#### Scenario: npm hides a version inside the release age

- **WHEN** a plan names `npm:beta` and npm lists no newer version of it
- **THEN** the report prints `held npm:beta` with the reason, beside the actions of the other targets

#### Scenario: A named cask is not installed

- **WHEN** a plan names a declared cask that Homebrew has not installed
- **THEN** the plan is refused with "declared but not installed"

#### Scenario: A plan without named targets

- **WHEN** a plan names no target
- **THEN** the report gives no reason for tools that have nothing newer

### Requirement: npm's own release age does not limit what the plan lists

`toolchain plan upgrade` SHALL ask npm for outdated globals with `min-release-age` set to 0, as
the census does, and SHALL leave the target's age to the age gate: a target inside the release
age is planned with its publish time and refused at apply unless it names an advisory, is
exempt or the owner acknowledges the age. A named target SHALL be reported as having nothing
newer only when npm reports no newer version at all.

#### Scenario: The newest release is an hour old

- **WHEN** `~/.npmrc` holds `min-release-age=1` and a global's newest release is an hour old
- **THEN** `toolchain plan upgrade` holds its action with that release and its publish time, and
  apply refuses it on the age gate

#### Scenario: An advisory names the young target

- **WHEN** npm's newest version of a global is inside the release age and OSV names an advisory
  for that version
- **THEN** the plan records the advisory on the action and the age gate passes it

### Requirement: An npm action excludes only its own package from npm's release age

An npm upgrade or rollback action SHALL carry an environment that names its own package in
`npm_config_min_release_age_exclude`, so a target the age gate passed installs while its
dependencies keep npm's release age.

#### Scenario: A permitted young npm target is installed

- **WHEN** apply runs the install action of a young npm target whose age gate passed
- **THEN** the command's environment names only that package in
  `npm_config_min_release_age_exclude`

### Requirement: A package manager's unreadable output is a command error

When a package manager prints output that is not the JSON or TOML the product reads,
`toolchain plan`, and `toolchain apply` when it re-plans before its gates, SHALL exit 2 with a
message naming the command and the parse failure, instead of raising a traceback, and SHALL
change nothing.

#### Scenario: npm prints a line that is not JSON

- **WHEN** `npm outdated -g --json` prints a line that is not JSON before its answer
- **THEN** `toolchain plan upgrade` exits 2 with a message naming `npm outdated` and the invalid
  JSON

#### Scenario: A uv receipt cannot be parsed

- **WHEN** a uv tool's `uv-receipt.toml` is not valid TOML
- **THEN** `toolchain plan upgrade uv:<name>` exits 2 with a message naming the tool and its
  receipt

### Requirement: A locked mise global moves through its lockfile

When the global mise lockfile exists beside the global config or `mise -C <home> settings get
locked` is true, a mise global upgrade or rollback SHALL run `mise lock --global <tool>@<version>`
before `mise use --global <tool>@<version>` only when the global config already requests that
version; otherwise it SHALL run the `mise use` alone. Each command SHALL run from the home
directory (`mise -C <home>`), so a project config in the caller's directory does not apply.

#### Scenario: A locked global tool is upgraded

- **WHEN** the global lockfile exists, the global config requests `latest` and a mise global tool
  is outdated
- **THEN** the plan's commands are `mise -C <home> lock --global <tool>@<version>` and `mise -C
<home> use --global <tool>@<version>`, in that order

#### Scenario: A locked global tool is rolled back

- **WHEN** the global lockfile exists, the global config requests the version the rollback asks
  for and a receipt's mise global is rolled back
- **THEN** the rollback's commands are `mise -C <home> lock --global <tool>@<version>` and
  `mise -C <home> use --global <tool>@<version>`

#### Scenario: The request differs from the version asked for

- **WHEN** the global lockfile exists and the global config's request for the tool differs from
  the version the plan asks for
- **THEN** the plan's commands are `mise -C <home> use --global <tool>@<version>` alone, because
  `mise lock` would record the old request's specifier and the use then refuses the new one

#### Scenario: An unlocked global tool is upgraded

- **WHEN** no global lockfile exists and locked mode is off
- **THEN** the plan's commands are `mise -C <home> use --global <tool>@<version>` alone
