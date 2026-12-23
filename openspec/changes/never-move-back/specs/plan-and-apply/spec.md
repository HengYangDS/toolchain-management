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
  resolves an older release
- **THEN** the plan holds no action for that tool

#### Scenario: The installed version's upload time cannot be read

- **WHEN** PyPI does not answer for the installed version and the compile resolves an older
  version
- **THEN** the plan holds no action for that tool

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
