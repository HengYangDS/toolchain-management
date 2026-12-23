## MODIFIED Requirements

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

## ADDED Requirements

### Requirement: Plan and apply report and exit by their outcome

`plan` and `apply` SHALL print a short English report or, with `--json`, one JSON object. `plan`
SHALL exit 0 when it wrote a plan and 2 when it cannot read the host, the catalog or the request.
`apply` SHALL exit 0 when every action and check passed, 1 when it was refused, stale, failed or
a check failed, and 2 when the plan or digest cannot be resolved.

#### Scenario: Apply is refused by a gate

- **WHEN** `toolchain apply` runs and a gate refuses the batch
- **THEN** the command prints each gate's result and exits 1 without creating a receipt
