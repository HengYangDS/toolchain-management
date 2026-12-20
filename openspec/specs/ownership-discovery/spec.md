# ownership-discovery Specification

## Purpose

What `toolchain status` computes read-only about software installed on this host that no
declared channel, no declared unmanaged source and no platform owner claims: the apps under
`/Applications` and the executables on `PATH`. It reports them with their paths and owner
candidates and changes nothing.

## Requirements

### Requirement: Status discovers installed software that nothing claims

`toolchain status` SHALL list every app bundle under `/Applications` and every executable in the
directories on `PATH` that no claim covers, each with its path and, for an executable, its
resolved path and the unclaimed app bundle containing it, if any. It SHALL read `/Applications`,
`PATH` and the channel prefixes the package managers report at run time, and SHALL NOT remove,
move or change any of them.

#### Scenario: An app no cask or policy entry names

- **WHEN** `/Applications` holds an app bundle whose path no declared cask's artifacts, `apps` or
  `paths` names, that has no App Store receipt and that no `[[unmanaged]]` entry claims
- **THEN** status lists the bundle under the unclaimed apps and exits 1

#### Scenario: Every app is claimed

- **WHEN** every app bundle and every PATH executable is claimed by a channel, an App Store
  receipt, a system directory or an unmanaged entry
- **THEN** status lists nothing unclaimed and its discovery finding does not change the exit code

### Requirement: An app is claimed by a cask, the App Store or an unmanaged entry

A `/Applications` app SHALL be claimed by a declared cask when its path is among the
`/Applications/<X>.app` paths the cask's Homebrew artifacts name, one of the cask entry's
`apps`, or under one of its `paths`; by the App Store when the bundle holds
`Contents/_MASReceipt`; or by an `[[unmanaged]]` entry whose `apps` or `paths` covers it.

#### Scenario: A cask's package installs an app its artifacts do not name

- **WHEN** a declared cask's entry lists `apps = ["/Applications/Helper.app"]`
- **THEN** `Helper.app` is claimed and not listed as unclaimed

#### Scenario: An App Store app

- **WHEN** an app bundle holds `Contents/_MASReceipt`
- **THEN** it is claimed by the App Store and not listed as unclaimed

### Requirement: A PATH executable is claimed by its directory or its resolved owner

A PATH executable SHALL be claimed when its directory lies under a channel prefix read at run
time or a system directory, or when its resolved path lies under a claim. One outside every
prefix and claim SHALL resolve through its symlink chain and be listed; the owner candidate
SHALL be the unclaimed app bundle containing its resolved path, or none.

#### Scenario: An executable is a symlink into a claimed app

- **WHEN** `/usr/local/bin/tool` is a symlink to `/Applications/Example.app/Contents/MacOS/tool`
  and a declared cask claims `Example.app`
- **THEN** discovery resolves the executable to that path and does not list it as unclaimed

#### Scenario: An executable points into an unclaimed app

- **WHEN** `/usr/local/bin/other` is a symlink to `/Applications/Other.app/Contents/MacOS/other`
  and no claim covers `Other.app`
- **THEN** discovery lists the executable with its resolved path and `Other.app` as its owner
  candidate

### Requirement: An unread claim source is reported, not called unclaimed

When a claim source cannot be read (a Homebrew query fails or times out), status SHALL report
that source's error and SHALL NOT report the apps or executables it would have claimed as
unclaimed. It SHALL still report the findings of the sources it could read.

#### Scenario: Homebrew cannot answer

- **WHEN** `brew info --json=v2 --cask` fails while status builds the cask claims
- **THEN** status reports the discovery as partly unread with the error, lists no app as
  unclaimed because of it, and exits 1
