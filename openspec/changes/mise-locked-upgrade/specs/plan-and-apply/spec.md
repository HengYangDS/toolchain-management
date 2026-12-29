## ADDED Requirements

### Requirement: A locked mise global moves through its lockfile

When the global mise lockfile exists beside the global config or `mise -C <home> settings get
locked` is true, a mise global upgrade or rollback SHALL run `mise lock --global <tool>@<version>`
before `mise use --global <tool>@<version>`; otherwise it SHALL run the `mise use` alone.

#### Scenario: A locked global tool is upgraded

- **WHEN** the global lockfile exists and a mise global tool is outdated
- **THEN** the plan's commands are `mise lock --global <tool>@<version>` and `mise use --global
<tool>@<version>`, in that order

#### Scenario: A locked global tool is rolled back

- **WHEN** the global lockfile exists and a receipt's mise global is rolled back
- **THEN** the rollback's commands are `mise lock --global <tool>@<version>` and `mise use
--global <tool>@<version>`

#### Scenario: An unlocked global tool is upgraded

- **WHEN** no global lockfile exists and locked mode is off
- **THEN** the plan's commands are `mise use --global <tool>@<version>` alone
