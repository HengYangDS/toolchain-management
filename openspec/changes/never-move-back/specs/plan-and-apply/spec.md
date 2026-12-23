## ADDED Requirements

### Requirement: No upgrade moves a version back

An upgrade plan SHALL hold no action whose target is an older release than the installed one, for every
channel whose planner chooses the target. Versions that differ only in a pre-release or build part SHALL
NOT count as older.

#### Scenario: npm's latest is older than the installed global

- **WHEN** `hyperframes` 0.10.63 is installed inside npm's `min-release-age` and npm names 0.10.60 as its
  latest
- **THEN** the plan holds no action for it and the census does not list it

#### Scenario: The installed uv release was withdrawn

- **WHEN** PyPI no longer has the installed release and the compile resolves a newer one
- **THEN** the action moves the tool to the newer one

## MODIFIED Requirements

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
  resolves an older version
- **THEN** the plan holds no action for that tool

#### Scenario: The installed version's upload time cannot be read

- **WHEN** PyPI does not answer for the installed version and the compile resolves an older
  version
- **THEN** the plan holds no action for that tool
