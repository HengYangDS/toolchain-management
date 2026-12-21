---
subject: toolchain-management:decision:go-tools-and-taps
role: decision
state: canonical
decision_id: DR-0008
decision_status: accepted
date: 2026-12-21
relations:
  current_owner: ../architecture/product.md
  constrained_by: dr-0003-governed-product.md
  updates: dr-0004-plan-and-apply.md
---

# DR-0008: Go Tools in Plan, Apply and Rollback, and Taps Stay Reconcile-Only

Purpose: preserve how phase 3 brings Go tools under plan, apply and rollback, where the
installed module and the latest version are read from, and why a tap is not a plan target.

## Context

DR-0004 and DR-0005 left Go and taps for a later Change of phase 3. The phase 3 design (D6)
fixed Go as one action per declared tool with the installed version read from the binary's
build info, the install command, the module proxy's publish time and a rollback that
reinstalls the previous version; taps add and remove by name only and are not upgrades.

Read on this host on 2026-12-21: the Go install folder is `/Users/yheng/go/bin`; the
declared tool's binary records the package path `github.com/Hyaxia/blogwatcher/cmd/blogwatcher`
and the module `github.com/Hyaxia/blogwatcher` at `v0.0.4`; the proxy setting is
`https://proxy.golang.org,direct`; the proxy answers `@latest` for the module path with
`v0.0.4` published 2026-08-31, while the same query for the package path returns 404. The
catalog declares that one Go tool, already at the proxy's latest, so no plan acts on the host
today.

## Decision

- A Go entry keeps the catalog's one field, the package path the install command names. A Go
  entry takes no `hold` field, as the host-catalog spec fixes.
- The planner reads the installed binary's build info (the Go version command with the binary): its module
  line names the module path and the installed version, and the binary path is the install
  folder that the Go env command names plus the last segment of the package path. A tool that is not installed,
  or whose binary records a development version instead of a released one, is refused.
- The target is the module proxy's `@latest` version for that module, with its publish time.
  The proxy is the first entry of the Go env command's proxy setting and must be an http or https URL; the module
  path is escaped the Go proxy way (an upper-case letter becomes an exclamation mark and its
  lower-case form). A proxy answer that cannot be read is refused naming the target.
- One action per outdated declared Go tool: the install command at the target version,
  verified by reading the installed version from the binary's build info, with the binary as
  its in-use path and OSV Go advisories for the module path when the target is inside the
  release age.
- The rollback action reinstalls the receipt's previous version with the same install command
  and verifies the recorded version. The module proxy keeps every published version, so the
  rollback needs nothing kept on the host.
- Taps stay reconcile-only: `tap` is not a plan channel, a tap target is refused as an
  unsupported channel, and no tap action is planned. Adding or removing a tap stays the
  native Homebrew tap and untap commands by hand until the product has an install or
  uninstall verb.

## Alternatives Rejected

- Probing proxy prefixes to find the module root: the installed binary's build info already
  names the module, and the plan needs the installed binary anyway.
- Resolving the module with the Go tool's module query on the package path: it answers 404 for
  the package path and needs the module path to succeed.
- A tap action in plan or apply: a tap is not an upgrade, and adding or removing one is an
  install or uninstall, which stays out of phase 3 until a verb exists.
- A Go census row: the plan reads the proxy directly, and a census would repeat the same query.

## Consequences and Boundary

- A Go plan needs the installed binary and the module proxy; the tests use fake runners and
  fabricated proxy answers.
- A Go tool built from a local checkout is refused until it is reinstalled at a released
  version.
- A real Go upgrade and rollback through the tool stay unverified on this host until the
  declared tool has a newer release.
- mas and the guide rewrite stay for later Changes of phase 3.

## Evidence and Revisit

Decided by the repository's owner on 2026-12-21 with the approval of the phase 3 design; the
OpenSpec Change `go-and-taps` carries it. Revisit when a second Go tool is declared, when a Go
tool's module is a major-version path whose install path differs from its module path, or when
an install or uninstall verb makes tap actions meaningful.
