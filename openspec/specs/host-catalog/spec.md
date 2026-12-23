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
`tools.toml` or named with its owner. An entry SHALL also accept `apps` (non-empty `/Applications/<name>.app`
paths) and `paths` (non-empty absolute paths, `~/` allowed), claiming installed apps and PATH
executables; any other key or malformed value SHALL be refused naming the entry and the key.

#### Scenario: A reader asks who updates Skills

- **WHEN** `toolchain status` runs
- **THEN** it lists Skills with the owner the policy names, beside every other unmanaged source

#### Scenario: An unmanaged entry names a relative path

- **WHEN** an `[[unmanaged]]` entry has `paths = ["Library/Toolbox"]`
- **THEN** loading fails naming the entry and the `paths` field

### Requirement: Shared package-manager state is refreshed only by a declared actor

`policy.toml` SHALL list in `execution.actors` the identities allowed to change shared
package-manager state. A command SHALL perform such a change only when its `--actor` equals one
of them.

#### Scenario: Another session runs the census

- **WHEN** `toolchain census` runs without an `--actor` listed in `execution.actors`
- **THEN** it does not run `brew update`, reads the Homebrew metadata as it is, and reports that
  the metadata was not refreshed

### Requirement: Catalog entries declare the installed paths they claim

Cask entries SHALL accept `apps` (non-empty `/Applications/<name>.app` paths) and `paths`
(non-empty absolute paths, `~/` allowed) that claim installed apps and PATH executables under
them for ownership discovery. Any other
channel carrying either field, or a malformed value, SHALL be refused naming the file, channel,
entry and field.

#### Scenario: A cask declares the helper app its package installs

- **WHEN** a cask entry declares `apps = ["/Applications/Helper.app"]`
- **THEN** the catalog loads and discovery treats `/Applications/Helper.app` as claimed by that
  cask

#### Scenario: A formula declares apps

- **WHEN** a formula entry carries `apps`
- **THEN** loading fails naming the formula channel, the entry and the field

### Requirement: A pnpm entry declares the service and backup a global may have

`tools.toml` SHALL accept `service` on pnpm entries: a table with `label` (the LaunchAgent
label), `health` (an http or https URL), `version_field` (the health response's version field)
and an optional `backup` with `command` (a non-empty list of one-line strings, `~/` resolved
against home) and `file_field` (the field naming the backup file). An unknown or missing key or
a malformed value SHALL be refused naming the entry and the field.

#### Scenario: A pnpm entry names its service

- **WHEN** a pnpm entry declares a service with its label, health URL and version field
- **THEN** the catalog loads and the plan reads the service's LaunchAgent state at run time

#### Scenario: A pnpm service names no health URL

- **WHEN** a pnpm entry's `service` table has no `health`
- **THEN** loading fails naming the pnpm channel, the entry and the field

### Requirement: Plan and gate settings are declared in the policy

`policy.toml` SHALL accept `age.advisories` (sources among the known advisory sources),
`execution.state_dir` (one line), and a `[preflight]` table with `max_swap_used_gib` (a positive
number), `memory_pressure_level` (an integer), `host_admission_dir` (one line),
`proof_bound_tools` and `coordinate` (lists of tool keys). A `[preflight]` table missing any of
the five keys, or holding an unknown key, SHALL be refused naming the table and the keys.

#### Scenario: A policy with an incomplete preflight

- **WHEN** `policy.toml` has a `[preflight]` table missing `host_admission_dir`
- **THEN** loading fails naming the missing keys and the command exits 2

#### Scenario: An unknown advisory source

- **WHEN** `age.advisories` names a source other than the known ones
- **THEN** loading fails naming the field

### Requirement: Post-batch checks are declared in the policy

`[[checks]]` entries SHALL each have a `kind` of `http` (with a `url` and no `paths`) or
`unchanged` (with a non-empty `paths` list and no `url`) and a non-empty `when` list of tool-key
patterns. Any other key, kind or type SHALL be refused naming the check.

#### Scenario: A check with an unknown kind

- **WHEN** a `[[checks]]` entry's `kind` is neither `http` nor `unchanged`
- **THEN** loading fails naming the check

### Requirement: Plan fields are declared on catalog entries

`tools.toml` SHALL accept `owner_exempt` on uv and mise entries, `moves_with` on uv entries as a
list of non-empty strings, `follows` on npm entries as `<channel>:<name>` naming a declared tool,
and `allow_scripts` on npm entries. A `follows` naming an undeclared tool SHALL be refused.

#### Scenario: An npm entry follows an undeclared tool

- **WHEN** an npm entry's `follows` names a tool that is not declared in the named channel
- **THEN** loading fails naming the entry and the target
