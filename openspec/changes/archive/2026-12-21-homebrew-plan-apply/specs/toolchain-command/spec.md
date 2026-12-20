## MODIFIED Requirements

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

## ADDED Requirements

### Requirement: Plan and apply report and exit by their outcome

`plan` and `apply` SHALL print a short English report or, with `--json`, one JSON object. `plan`
SHALL exit 0 when it wrote a plan and 2 when it cannot read the host, the catalog or the request.
`apply` SHALL exit 0 when every action and check passed, 1 when it was refused, stale, failed or
a check failed, and 2 when the plan or digest cannot be resolved.

#### Scenario: Apply is refused by a gate

- **WHEN** `toolchain apply` runs and a gate refuses the batch
- **THEN** the command prints each gate's result and exits 1 without creating a receipt
