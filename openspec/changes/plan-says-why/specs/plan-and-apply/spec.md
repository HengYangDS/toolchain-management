## ADDED Requirements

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

## MODIFIED Requirements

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
