# host-catalog Specification

## Purpose

The declared software of one host and the policy that governs it, kept as configuration beside
the engine: which tools each channel should hold, what is held back and why, where the release
age is read, who may refresh shared package-manager state, and which sources of host software
are owned elsewhere. The engine reads these facts and holds no host path, name or decision.

## Requirements

### Requirement: Host decisions live in the catalog

The catalog SHALL be one directory holding `tools.toml` (the declared software of each channel)
and `policy.toml` (the policy). Every value that describes or decides for one host (a tool, a
version pin, a hold and its reason, the release-age source, an actor, an owner of an unmanaged
source, a local wheel) SHALL be declared there, and the engine SHALL derive its behavior from
those declarations and from what the package managers report at run time.

#### Scenario: A hold gets a new reason

- **WHEN** the reason a tool is held back changes
- **THEN** one entry in `tools.toml` changes, and no engine code changes

#### Scenario: The npm channel's executable

- **WHEN** the catalog's mise channel declares `npm`
- **THEN** the npm channel runs the `npm` that mise resolves, and otherwise the `npm` on `PATH`

### Requirement: The catalog is found from one place

A command SHALL read the catalog named by `--catalog <dir>`; without that option it SHALL read
the directory named by `catalog` in `$XDG_CONFIG_HOME/toolchain-management/config.toml`
(`~/.config/toolchain-management/config.toml` when `XDG_CONFIG_HOME` is unset or relative),
where `~/` expands to the home directory. A configuration file that cannot be read or parsed SHALL
be refused by its full path with exit 2.

#### Scenario: No catalog is configured

- **WHEN** neither `--catalog` nor the configuration file names a catalog
- **THEN** the command exits 2 and names the configuration file and the key to set

### Requirement: The catalog is validated before any command reads the host

Loading SHALL refuse a catalog with an unknown top-level key, an unknown field for its channel, a
value of the wrong type, a multi-line string, a duplicate name within a channel, a uv entry with
both a version pin and a source path, a uv name that is not PEP 503 normalized, a local file
reference that does not exist, or a policy key it does not know. The refusal SHALL name the file,
the channel or table, the entry and the field, and the command SHALL exit 2 without reading the
host.

#### Scenario: A uv entry names a missing wheel

- **WHEN** a uv entry's `path` or a `file://` reference in its `with` list names a file that does
  not exist
- **THEN** loading fails naming the entry and the missing file, and no channel is read

#### Scenario: A hold on a channel the census does not read

- **WHEN** an entry outside the formulae, casks, npm and uv channels carries `hold`
- **THEN** loading fails naming the channel and the field

### Requirement: Relative references resolve against the catalog

A relative local path or `file://` reference in the catalog SHALL resolve against the catalog
directory, and a `~/` reference against the home directory, so that the same catalog gives the
same result from any working directory.

#### Scenario: A wheel shipped with the catalog

- **WHEN** a uv entry's `path` is `vendor/<wheel>`
- **THEN** reconcile compares the installed receipt with `<catalog>/vendor/<wheel>` as an absolute
  file URL, whichever directory the command runs in

### Requirement: Every other source of host software has a declared owner

`policy.toml` SHALL list, as `[[unmanaged]]` entries with a `source` and an `owner`, each source
of host software that the catalog does not manage, so that a source is either declared in
`tools.toml` or named with its owner.

#### Scenario: A reader asks who updates Skills

- **WHEN** `toolchain status` runs
- **THEN** it lists Skills with the owner the policy names, beside every other unmanaged source

### Requirement: Shared package-manager state is refreshed only by a declared actor

`policy.toml` SHALL list in `execution.actors` the identities allowed to change shared
package-manager state. A command SHALL perform such a change only when its `--actor` equals one
of them.

#### Scenario: Another session runs the census

- **WHEN** `toolchain census` runs without an `--actor` listed in `execution.actors`
- **THEN** it does not run `brew update`, reads the Homebrew metadata as it is, and reports that
  the metadata was not refreshed
