# Design: go-and-taps

## Context

Phase 3's design (`~/projects/handoffs/2026-12-20-toolchain-phase3/design.md`, D6) fixes Go as
one action per declared tool: observation reads `go version -m <binary>` for the module version,
the action is `go install <module>@<version>`, a version's publish time is the module proxy's
`.info` `Time`, and rollback reinstalls the previous version. Taps add and remove by name only
(`brew tap`, `brew untap`) and are not upgrades, so they stay reconcile-only until an install or
uninstall verb exists.

Read on 2026-12-21 on this host: `go env GOBIN GOPATH` is `/Users/yheng/go/bin` and
`/Users/yheng/go`; `go version -m ~/go/bin/blogwatcher` prints `path
github.com/Hyaxia/blogwatcher/cmd/blogwatcher` and `mod github.com/Hyaxia/blogwatcher v0.0.4
h1:...`; `go env GOPROXY` is `https://proxy.golang.org,direct`; the proxy's `@latest` for the
module path returns `{"Version":"v0.0.4","Time":"2026-08-31T18:27:23Z"}`, while the same query
for the package path `.../cmd/blogwatcher` returns 404. The catalog declares that one Go tool,
installed at v0.0.4, which is the proxy's latest, so no plan acts on this host today.

## Goals / Non-Goals

- Goals: `toolchain plan upgrade go:<name>`, apply verify and rollback for declared Go tools,
  with the same contract as the other channels (digest-bound plan, gates, receipt, verify,
  stop on first failure).
- Non-Goals: taps in plan or apply; an install or uninstall verb; a Go census row; a Go
  toolchain version manager (`mise` owns Go itself).

## Decisions

### D1. The installed binary's build info names the module

`go install` takes a package path (`.../cmd/blogwatcher`) but the proxy answers `@latest` only
for the module path (`github.com/Hyaxia/blogwatcher`). The installed binary's `go version -m`
output records both the package `path` and the `mod` line with the module path and version, so
the planner reads the module path and the installed version from it. A binary that records no
released module version (a `(devel)` build) is refused rather than guessed at.

### D2. The module proxy comes from `go env GOPROXY`

The planner reads `go env GOPROXY` and takes its first entry; a proxy entry that is not an http
or https URL (for example `direct` alone) is refused with the error named. The module path is
escaped the Go proxy way: each upper-case letter becomes `!` and its lower-case form. The
`@latest` document's `Version` is the target and its `Time` the publish time.

### D3. One action per outdated declared Go tool

The action's command is `go install <name>@<target>`; its verify reads the binary's recorded
version; its in-use path is the installed binary; its before state records the installed
version and module. Advisories are the OSV Go ecosystem's for the module path at the target
version, queried only when the target is inside the release age, as for npm and uv.

### D4. Rollback reinstalls the previous version

The rollback action runs `go install <name>@<from>` and verifies the recorded version equals the
receipt's previous version. Go's module proxy keeps every published version, so the rollback
needs nothing kept on the host; the plan notes nothing else.

### D5. Taps stay reconcile-only

`tap` is not a plan target: a request naming `tap:<name>` is refused as an unsupported channel,
and no tap action is planned. Taps are reconciled by `toolchain reconcile` and exported in the
Brewfile; adding or removing one is `brew tap` or `brew untap` by hand until the product has an
install or uninstall verb.

## Risks / Trade-offs

- A Go tool built from a local checkout records `(devel)` and is refused; the owner reinstalls
  it with `go install <name>@<version>` first.
- The proxy's `@latest` ignores prereleases by the Go module protocol; a module with only
  prerelease tags has no latest and is refused with the proxy's error.
- A real Go upgrade and rollback are unverified on this host until the declared tool has a
  newer release.

## Migration Plan

Land the Change, reinstall the `toolchain` uv tool from the checkout; no catalog change.
