## MODIFIED Requirements

### Requirement: A uv upgrade targets the newest version the release-age window allows

`toolchain plan upgrade` SHALL resolve each uv tool it plans to move with the tool's requirement
unpinned (extras kept) under `--exclude-newer` at the release age, and SHALL take the resolved
version as the action's target. When the resolved version is the installed one, or the installed
version's PyPI upload time is within the window or cannot be read, the plan SHALL hold the tool
at its installed version instead of moving it back.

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

### Requirement: A uv upgrade records the catalog follow-up it leaves

A uv upgrade action SHALL carry a `catalog_followup` naming the `spec` and the `with` list the
receipt will hold after the install when the catalog's declared requirement or `with` list
differs; `spec` is the main requirement's specifier: `==<target>` when the tool moved, the
receipt's own when only named packages moved, null when it has none.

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

## ADDED Requirements

### Requirement: A uv compile that holds the tool still moves named packages

When the compile resolves the tool to its installed version and the request names `--package`s,
the plan SHALL compile again from the receipt's own requirements with only the named packages
moving, and the action SHALL hold the tool at its installed version.

#### Scenario: The tool waits for the window while a package is named

- **WHEN** `toolchain plan upgrade uv:alpha --package beta` runs and the compile resolves
  `alpha` to its installed version but `beta` to a newer allowed version
- **THEN** the action moves only `beta`, its install command keeps the receipt's own `alpha`
  requirement and requires `beta==<resolved>`, and the tool's version is unchanged
