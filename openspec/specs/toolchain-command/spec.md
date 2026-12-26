# toolchain-command Specification

## Purpose

One command, `toolchain`, through which the owner and every agent read the state of this host's
software: whether the catalog is valid, how the host differs from it, what may be upgraded and
whether it has passed the release age, and the Brewfiles a rebuild needs. In this phase every
verb reads; none installs, upgrades or removes software.

## Requirements

### Requirement: One command with read-only verbs

The command SHALL offer the verbs `status`, `reconcile`, `census`, `export`, `plan` and `apply`.
`status`, `reconcile`, `census` and `export` SHALL NOT install, upgrade, remove, pin or unpin
software; the one change any of them makes is the census's refresh of Homebrew metadata under the
host catalog's actor rule. `plan` SHALL change no host software. `apply` SHALL change host
software only through the plan-and-apply contract.

#### Scenario: Listing the verbs

- **WHEN** `toolchain --help` runs
- **THEN** it lists exactly `status`, `reconcile`, `census`, `export`, `plan` and `apply`

#### Scenario: A read-only verb is asked to change the host

- **WHEN** `toolchain reconcile`, `status`, `census` or `export` runs
- **THEN** no host software is installed, upgraded, removed, pinned or unpinned

### Requirement: Output and exit codes are the same contract on every verb

Every verb except `export` SHALL print a short English report, or with `--json` one JSON object
holding the same result. Exit code SHALL be 1 when a channel could not be read; for `reconcile`
and `status` also when the host differs from the catalog; for `status` also when discovery finds
anything unclaimed or unread; 2 for a usage error or an unloadable catalog; and 0 otherwise.
Newer versions are the census's result, not a finding.

#### Scenario: One channel cannot be read

- **WHEN** one package manager fails or times out during `reconcile` or `census`
- **THEN** that channel reports its error, every other channel is still read and reported, and the
  command exits 1

#### Scenario: The catalog agrees but an app is unclaimed

- **WHEN** every channel agrees with the catalog and `/Applications` holds an app no claim covers
- **THEN** status reports the app as unclaimed and exits 1

### Requirement: Reconcile compares the catalog with the installed host

`toolchain reconcile [--channel C]...` SHALL report, for each of the channels tap, formula, cask,
mas, go, npm, uv, pnpm and mise, the number declared and installed, the entries declared but not
installed, the entries installed but not declared, and the declared entries that differ.

#### Scenario: The host agrees

- **WHEN** every channel holds exactly what the catalog declares
- **THEN** reconcile reports every channel as agreeing and exits 0

### Requirement: Each channel defines what differs

For formulae only those installed on request SHALL count as installed but undeclared. For uv a
difference SHALL be any change of the main requirement, its extras, its version pin, its source
path or its `with` requirements, read from the tool's receipt. For mise a difference SHALL be an
installed or requested version other than the declared one. The npm channel's own `npm` package
is its runtime and SHALL NOT be compared.

#### Scenario: A uv tool was reinstalled with another extra

- **WHEN** a uv tool's receipt lists extras the catalog entry does not declare
- **THEN** reconcile reports the entry under the uv channel's differences with the declared and the
  installed requirement, and exits 1

#### Scenario: A dependency installed by Homebrew

- **WHEN** a formula is installed only as another formula's dependency and the catalog does not
  declare it
- **THEN** reconcile does not report it

### Requirement: Census judges each upgrade against the release age

`toolchain census [--channel homebrew|uv|npm]...` SHALL list each newer version the channel's
package manager reports, with the installed and newest versions, the newest version's publish
time, whether the change is a major one, `age_ok`, and its holds. The release age SHALL be read
on each run from the source `policy.toml` names. `age_ok` SHALL be true when the publish time is
at least the release age ago, false when it is younger, and null when the publish time could not
be read.

#### Scenario: A formula published an hour ago

- **WHEN** the release age is 24 hours and a formula's newest commit reached its tap an hour ago
- **THEN** census lists it with `age_ok` false

#### Scenario: The registry cannot be reached

- **WHEN** the publish time of a candidate cannot be read
- **THEN** census lists it with `age_ok` null and a note naming why, and does not count it as ready

### Requirement: Publish times come from each channel's origin

A Homebrew publish time SHALL be the time the version Homebrew offers on this host reached its tap:
the merge time of the pull request, else the commit time, of the newest commit to the formula or
cask file as of the tap commit Homebrew's metadata was read from. A uv publish time SHALL be the
PyPI upload time, and an npm one the registry time, of the newest version.

#### Scenario: A commit merged a day after it was written

- **WHEN** a formula's newest commit was authored yesterday and its pull request merged today
- **THEN** the census takes today's merge time as the publish time

#### Scenario: A later version reaches the tap after the metadata was read

- **WHEN** Homebrew's metadata offers 2.100.31 and the tap has since taken 2.100.33
- **THEN** the publish time is the time 2.100.31 reached the tap

#### Scenario: The file changed again without a new version

- **WHEN** a formula's bottle was rebuilt after its version reached the tap
- **THEN** the publish time is the time of the rebuild, so the version is never shown as older than
  the file Homebrew installs from

### Requirement: Holds come from the package manager and the catalog

A candidate's holds SHALL include a Homebrew pin with its version, an exact `==` pin in a uv
tool's receipt, the reason of a catalog entry's `hold`, and, for the npm channel's own `npm`
package, that it is the channel's runtime and moves with its installer.

#### Scenario: A pinned formula with a reason

- **WHEN** a formula is pinned in Homebrew and its catalog entry has `hold = "<reason>"`
- **THEN** census lists the formula with both the pin and the reason as holds

### Requirement: Export prints the Brewfiles from the catalog

`toolchain export brewfile` SHALL print a Brewfile for the taps, formulae, casks, App Store apps,
Go tools and npm globals, and `toolchain export brewfile-uv` one for the uv tools, both on
standard output, in catalog order, with each entry's options and comments. Local file references
SHALL be printed as absolute `file://` URLs resolved against the catalog.

#### Scenario: Rebuilding the uv tools on a fresh host

- **WHEN** `toolchain export brewfile-uv` is saved to a file and read by `brew bundle`
- **THEN** each uv line names the same requirement, extras, pin and `with` requirements as the
  catalog, and a local wheel by its absolute file URL

### Requirement: Status summarizes the host in one read

`toolchain status` SHALL report whether the catalog loaded, the count of entries per channel, a
reconcile summary naming every channel that differs, every unmanaged source with its owner, and
the ownership discovery result: unclaimed apps and PATH executables with their paths and owner
candidates, and any claim source unread. It SHALL exit 0 when every channel agrees and nothing
is unclaimed; otherwise 1.

#### Scenario: One channel differs

- **WHEN** one channel has an undeclared entry
- **THEN** status names that channel, lists the unmanaged sources, and exits 1

#### Scenario: An executable outside every channel prefix

- **WHEN** `PATH` holds an executable under no channel prefix or system directory and nothing
  claims its resolved path
- **THEN** status lists its path and reports no owner candidate for it

### Requirement: Plan and apply report and exit by their outcome

`plan` and `apply` SHALL print a short English report or, with `--json`, one JSON object. `plan`
SHALL exit 0 when it wrote a plan and 2 when it cannot read the host, the catalog or the request.
`apply` SHALL exit 0 when every action and check passed, 1 when it was refused, stale, failed or
a check failed, and 2 when the plan or digest cannot be resolved.

#### Scenario: Apply is refused by a gate

- **WHEN** `toolchain apply` runs and a gate refuses the batch
- **THEN** the command prints each gate's result and exits 1 without creating a receipt

### Requirement: A uv receipt's own exclude-newer does not limit what is listed

The census SHALL ask uv for outdated tools with no `exclude-newer` cutoff, and the plan with the
release age, each in place of the cutoff a tool's receipt keeps.

#### Scenario: The receipt keeps a date in the past

- **WHEN** the receipt of `semble` 0.9.1 holds `exclude-newer = "2026-12-13T11:40:07Z"` and PyPI has
  0.9.2 since 2026-12-15
- **THEN** the census lists 0.9.2 with its publish time and age, and the plan moves the tool to it once
  it is past the release age

### Requirement: npm's own release age does not limit what the census lists

The census SHALL ask npm for outdated globals with `min-release-age` set to 0, in place of the value npm's
configuration holds, and SHALL judge the age itself.

#### Scenario: The newest release is an hour old

- **WHEN** `~/.npmrc` holds `min-release-age=1` and a global's newest release is an hour old
- **THEN** the census lists that release with `age_ok` false

### Requirement: A uv receipt's missing interpreter does not stop the command

The uv upgrade and rollback commands SHALL pass the receipt's `python` as `--python` while it is
usable: a recorded value that is not an absolute path is a uv python request and is passed as
recorded, and an absolute path is passed only while it is an executable file. For an unusable
absolute path they SHALL leave the interpreter choice to uv, and the action's notes SHALL name the
dropped path.

#### Scenario: The receipt records a version request

- **WHEN** the receipt of `hindsight-embed` records `python = "3.13"`
- **THEN** the upgrade and rollback commands pass `--python 3.13` and the notes name no dropped
  interpreter

#### Scenario: The receipt records a removed Cellar interpreter

- **WHEN** the receipt of `openevolve` 0.4.1 records
  `/opt/homebrew/Cellar/python@3.14/3.14.10/.../python3.14` and that path no longer exists
- **THEN** the upgrade command has no `--python` argument, the action's notes name the dropped
  path, and uv chooses its default interpreter

#### Scenario: A rollback drops a removed interpreter

- **WHEN** the saved receipt records an interpreter that no longer exists
- **THEN** the rollback command has no `--python` argument, its notes name the dropped path, and
  its verification compares the requirement and the pins with the saved receipt and freeze rather
  than the receipt bytes

#### Scenario: The receipt records an interpreter that exists

- **WHEN** the receipt's `python` path exists as an executable file
- **THEN** the upgrade and rollback commands pass it as `--python`

### Requirement: The global mise tools are read from the root directory

The mise channel SHALL list the global tools with `mise -C / ls --global --json`, so a tool
that the caller's directory also pins in its own mise config is still reported as a global tool.

#### Scenario: The caller's directory pins the same global tool

- **WHEN** `github:HengYangDS/ethos@0.3.0-beta.1` is the global mise tool and is also pinned by
  the mise config of the directory `toolchain reconcile` runs in
- **THEN** the mise channel lists it with `mise -C / ls --global --json` and compares it with
  the catalog like any other global tool
