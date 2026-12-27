## ADDED Requirements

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

## MODIFIED Requirements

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
