---
subject: toolchain-management:architecture:product
role: explanation
state: canonical
relations:
  part_of: ../README.md
  constrained_by: ../decisions/dr-0003-governed-product.md
---

# The toolchain product

Purpose: explain how the `toolchain` command is built, what it reads, what it will do in each
phase, and where a later need joins it.

## Engine and catalog

```text
engine: src/toolchain_management/           catalog/ (this host)
  catalog.py     load and check            <-  tools.toml    desired state of nine channels
  channels/      one module per manager    <-  policy.toml   age source, actors, owners elsewhere
  reconcile.py   declared against host     <-  vendor/       local wheels a uv entry names
  census.py      newer versions, age, holds
  brewfile.py    exports for brew bundle
  plan_homebrew.py  Homebrew formula and cask actions, bundles and kegs
  ownership.py   apps and PATH executables nothing claims
  status.py      one read of everything
  cli.py         the verbs
```

The engine holds no host decision. It finds the catalog from `--catalog <dir>`, else from the key
`catalog` in `$XDG_CONFIG_HOME/toolchain-management/config.toml` (default `~/.config/...`);
that one line is the only file outside the repository a user writes. A relative path in the
catalog resolves against the catalog's directory, and `~/` against the home directory. Host
paths (`uv tool dir`, `go env GOBIN`, `mise which npm`) are read from the tools at run time.

Each fact has one owner, and the product reads it there:

| Fact                                  | Owner                                   |
| ------------------------------------- | --------------------------------------- |
| What should be installed              | `catalog/tools.toml`                    |
| The release age                       | mise's setting that `policy.toml` names |
| How a uv tool was resolved            | its receipt, `uv-receipt.toml`          |
| What Homebrew installed, and its pins | Homebrew                                |
| Why a version is held                 | the entry's `hold` in `tools.toml`      |
| Who owns software not declared here   | `unmanaged` in `policy.toml`            |

## Commands

| Verb                                     | Effect        | What it does                                                                                                                             |
| ---------------------------------------- | ------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| `toolchain status`                       | read          | Catalog counts, which channels differ, the owners of the rest, and what nothing claims                                                   |
| `toolchain reconcile [--channel C]`      | read          | Declared against installed, per channel                                                                                                  |
| `toolchain census [--channel C]`         | read, network | Newer versions of Homebrew, uv and npm software, with age and holds                                                                      |
| `toolchain export brewfile\|brewfile-uv` | read          | A Brewfile on stdout, for `brew bundle` and a rebuild of the host                                                                        |
| `toolchain plan upgrade\|rollback`       | read, network | Actions, closure, checks and digest for uv, npm, mise, pnpm globals, Go tools, App Store apps and Homebrew formulae and casks; no change |
| `toolchain apply <plan> --expect-digest` | changes host  | Gates, receipt, verified actions, checks; never rolls back itself                                                                        |

`status`, `reconcile` and `census` take `--json`. Exit 0 means nothing to report; 1 means a
channel could not be read, or, for `reconcile` and `status`, that the host differs, and for
`status` that discovery found an app or PATH executable no claim covers or a claim source it
could not read; 2 means a usage error or a catalog that cannot be loaded. A newer version is
the census's result, not a finding.

The census reads the age on every run. A Homebrew version's age is the merge of the pull request
that brought the newest commit to its formula or cask file, as of the tap commit in Homebrew's
metadata, or that commit's time when it was pushed directly; npm and uv versions take the
registry's publish time. A time that cannot be read leaves the version's age unknown, which never
passes. `brew update` runs first only when
`--actor` names an actor in `execution.actors`, the role that owns the host's Homebrew; the check
is declared, not cryptographic.

## Phases

1. **The read-only product**, with ETHOS adopted: the four verbs above. The earlier scripts'
   results are kept field by field, apart from the uv wheel paths that moved with the catalog.
2. **Plan, apply and rollback for uv, npm and mise**, the channels whose rollback has been
   rehearsed. Built in the Change `plan-apply-rollback`: `toolchain plan` writes the actions,
   closure changes, checks and digest of a request; `toolchain apply <plan> --expect-digest D
--actor A` plans again from a fresh reading, refuses when the digest differs, runs the gates,
   saves a receipt before each action, runs one action at a time and verifies it; `plan rollback
<receipt>` prepares the undo. Done when one upgrade and its rollback in each of the three
   channels restore the receipt or configuration byte for byte (rehearsed on this host after
   landing).
3. **The other channels and the guide.** Homebrew formulae and casks (their rollback rehearsed
   before it is offered), pnpm with its service's backup, the App Store, Go and taps; the upgrade
   guide then names the product's commands. Done when a real Homebrew batch runs through it.
   The Change `homebrew-plan-apply` builds the Homebrew actions and read-only ownership discovery
   in `status`; the Change `homebrew-rollback` offers a formula rollback from the kept keg after
   the 2026-12-20 rehearsal passed (DR-0006), and a cask rollback stays not offered because
   Homebrew keeps no previous copy of its app bundle. The Change `pnpm-service-backup` plans pnpm
   globals with their service's backup, restart and health check, and names the backup file on
   rollback (DR-0007). The Change `go-and-taps` plans Go tools from the module proxy's latest
   version with a reinstall rollback, and keeps taps reconcile-only (DR-0008). The Change
   `mas-upgrade` upgrades outdated App Store apps while they are not running, with no rollback
   (DR-0009); the guide rewrite stays for the last Change.

## Where an extension joins

- **A new channel** is one module under `channels/` with its reader, a key in
  `catalog.CHANNELS` and its fields in `catalog.FIELDS`.
- **A new host rule** is a key in `policy.toml`, checked in `catalog.check_policy`; the engine
  takes no default that encodes a host decision.
- **The catalog in its own repository**: `--catalog` and the configuration file already take any
  directory, so the catalog can move out if a catalog-only change through ETHOS costs more than
  30 minutes end to end (DR-0003).
- **Discovery of unowned software** is `ownership.py`: it lists apps and PATH executables no claim
  covers; a new claim source is a field on `[[unmanaged]]` or a channel prefix in `prefixes`.

## Not built

Nix in any form (DR-0002); repository dependencies, Skills and local model weights, which have
their own owners; other hosts, although the engine holds no path of this one.
