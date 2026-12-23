## ADDED Requirements

### Requirement: The report says why a named target does not move

A plan report SHALL name every target of the request that has no action, with a reason. A target
whose planner gives no reason of its own SHALL be reported as having no newer version listed by its
channel. The reasons SHALL be kept in the plan file and SHALL NOT be part of the digest.

#### Scenario: npm hides a version inside the release age

- **WHEN** a plan names `npm:beta` and npm lists no newer version of it
- **THEN** the report prints `held npm:beta` with the reason, beside the actions of the other targets

#### Scenario: A plan without named targets

- **WHEN** a plan names no target
- **THEN** the report gives no reason for tools that have nothing newer

## MODIFIED Requirements

### Requirement: The app-running gate refuses a running cask app

The `app-running` gate SHALL refuse a cask action without acknowledgement when `ps -axo pid=,comm=`
lists a process whose executable path starts with `<bundle>/Contents/` for any bundle the action
names, naming the pids. A process that names the bundle only in its arguments SHALL NOT refuse it.
The gate SHALL refuse when `ps` fails.

#### Scenario: A cask app is running

- **WHEN** the app of a planned cask is running at apply time
- **THEN** the `app-running` gate refuses the batch, names the pid, and apply exits 1 without a
  receipt

#### Scenario: A process outside the bundle names it

- **WHEN** the app has quit and a process that runs from another path has the bundle's path in its
  arguments
- **THEN** the `app-running` gate passes
