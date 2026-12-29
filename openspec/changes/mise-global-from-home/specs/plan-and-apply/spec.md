## MODIFIED Requirements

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
