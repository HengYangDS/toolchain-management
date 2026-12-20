## MODIFIED Requirements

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

## ADDED Requirements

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
