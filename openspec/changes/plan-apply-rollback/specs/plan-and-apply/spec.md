## Purpose

The plan, apply and rollback verbs for the uv, npm and mise channels: what a plan binds by
its digest, which gates guard an apply, what a receipt keeps, and how each channel's
rollback is verified. An apply changes host software only after the owner has seen that
plan and said yes.

## ADDED Requirements

### Requirement: Plan observes the host and changes nothing

`toolchain plan upgrade [CHANNEL:NAME ...] [--package NAME]...` SHALL observe the uv, npm and
mise channels the request names, or every declared tool of those channels when it names none,
build the actions, and write the plan to `<state_dir>/plans/<digest>.json`. It SHALL NOT change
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
`execution.actors`, when the memory readings exceed the declared swap limit or pressure level,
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

When an action changes a value the catalog declares (a mise entry pinned to an exact version),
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
