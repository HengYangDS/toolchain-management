## ADDED Requirements

### Requirement: Go tools plan one action per outdated declared tool

`toolchain plan upgrade` SHALL accept `go:<name>` targets and, with no target, plan every
outdated declared Go tool from the module proxy's `@latest` version of the module the installed
binary records, with its publish time and OSV Go advisories. An undeclared, uninstalled or
development-build tool, an unreadable proxy answer and a `tap:<name>` target SHALL be refused.

#### Scenario: A Go tool is outdated

- **WHEN** `toolchain plan upgrade go:github.com/Hyaxia/blogwatcher/cmd/blogwatcher` runs and
  the module proxy's latest version is newer than the binary's recorded version
- **THEN** the plan holds one action from the installed version to the proxy's latest version,
  with its publish time, and changes nothing on the host

#### Scenario: A Go tool is up to date

- **WHEN** the proxy's latest version equals the binary's recorded version
- **THEN** the plan holds no action for it

#### Scenario: A tap is named as a target

- **WHEN** the target is `tap:steipete/tap`
- **THEN** the plan is refused naming the unsupported channel, because taps stay reconcile-only

### Requirement: Go apply verifies the installed binary and rollback reinstalls the previous version

After a Go action's commands succeed, apply SHALL verify the installed version from the
binary's build info and record `verify_failed` on a mismatch. `toolchain plan rollback
<receipt>` SHALL plan, for each Go action that ran, one rollback action that reinstalls the
receipt's previous version with `go install` and verifies the recorded version.

#### Scenario: A Go upgrade is verified

- **WHEN** `go install <name>@<target>` succeeded and the binary records the target version
- **THEN** the action is recorded `ok`

#### Scenario: The binary still records the old version

- **WHEN** the binary records a version other than the target
- **THEN** the action is recorded `verify_failed` and apply exits 1

#### Scenario: A Go upgrade is rolled back

- **WHEN** `toolchain plan rollback` names a receipt whose Go action ran
- **THEN** the plan holds one rollback action that reinstalls the receipt's previous version
  and verifies it
