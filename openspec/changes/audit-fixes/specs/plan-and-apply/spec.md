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

### Requirement: A package manager's unreadable output is a command error

When a package manager prints output that is not the JSON or TOML the product reads,
`toolchain plan` and `toolchain apply` SHALL exit 2 with a message naming the command and the
parse failure, instead of raising a traceback, and SHALL change nothing.

#### Scenario: npm prints a line that is not JSON

- **WHEN** `npm outdated -g --json` prints a line that is not JSON before its answer
- **THEN** `toolchain plan upgrade` exits 2 with a message naming `npm outdated` and the invalid
  JSON

#### Scenario: A uv receipt cannot be parsed

- **WHEN** a uv tool's `uv-receipt.toml` is not valid TOML
- **THEN** `toolchain plan upgrade uv:<name>` exits 2 with a message naming the tool and its
  receipt
