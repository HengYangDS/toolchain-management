## ADDED Requirements

### Requirement: Only what a plan moves makes it stale

The digest of an upgrade plan SHALL cover the request, the catalog's bytes, the actions with the
files they save, and the paths their commands use. A plan with a formula action SHALL also cover
the names of all outdated formulae, because `brew upgrade` moves outdated dependents too. Another
version of a uv tool, npm or pnpm global, Go tool, App Store app or cask that the plan does not
move SHALL NOT change the digest.

#### Scenario: Another cask becomes outdated after the owner confirmed a plan

- **WHEN** a plan moves `cask:orca` and another cask becomes outdated before apply
- **THEN** the fresh digest equals the plan's and apply goes on to the gates

#### Scenario: Another formula becomes outdated after the owner confirmed a plan

- **WHEN** a plan moves `formula:jq` and `wget` becomes outdated before apply
- **THEN** apply reports `plan_stale` and changes nothing

#### Scenario: The target moves after the owner confirmed a plan

- **WHEN** a plan moves `formula:jq` to 1.8 and Homebrew offers 1.9 before apply
- **THEN** apply reports `plan_stale` and changes nothing

### Requirement: The report names each held uv tool and its reason

A plan report SHALL name every uv tool the plan holds at its installed version, with the reason.
The reason SHALL be kept in the plan file and SHALL NOT be part of the digest.

#### Scenario: No newer version has passed the release age

- **WHEN** uv resolves nothing newer than the installed `alpha` under the release age and the
  receipt's other requirements
- **THEN** the report prints `held uv:alpha` with that reason

#### Scenario: A held tool's named package moves

- **WHEN** the plan holds `alpha` and moves the named package `beta`
- **THEN** the report prints both the action and `held uv:alpha` with its reason

## MODIFIED Requirements

### Requirement: A uv upgrade targets the newest version the release-age window allows

`toolchain plan upgrade` SHALL resolve each uv tool it plans to move with the tool's requirement
unpinned (extras kept) under `--exclude-newer` at the release age, and SHALL take the resolved
version as the action's target. When the resolved version is the installed one, or the installed
version's PyPI upload time is within the window or cannot be read, the plan SHALL hold the tool
at its installed version instead of failing or moving it back.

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

### Requirement: A uv upgrade records the catalog follow-up it leaves

A uv upgrade action SHALL carry a `catalog_followup` naming the `spec` and the `with` list the
receipt will hold after the install when the catalog's declared requirement or `with` list
differs; `spec` is the main requirement's specifier: `==<target>` when the tool moved, the
receipt's own when only named packages moved, null when it has none. `toolchain apply` SHALL print
the follow-up and SHALL NOT write the catalog.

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

- **WHEN** the installed `alpha` is inside the window, so uv cannot select it, and `beta` is named
- **THEN** the plan fails and names the hold

#### Scenario: The installed upload time is unread while a package is named

- **WHEN** PyPI does not answer for the installed `alpha` and `beta` has a newer allowed version
- **THEN** the action moves only `beta`
