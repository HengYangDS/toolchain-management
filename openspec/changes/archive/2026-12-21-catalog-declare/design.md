## Context

See proposal.md - Why. Both tools are already installed; only the declaration is missing.

## Goals / Non-Goals

- Goals: declare both tools so the catalog matches the host.
- Non-Goals: changing versions, holds or policy; uninstalling either tool.

## Decisions

- `cosign` gets the description `brew info` reports (Container Signing) and sits between
  `coreutils` and `cue`, where `brew bundle dump` prints it, so a fresh dump still diffs only by
  real changes.
- `rust-anything` is declared by name only in the npm list between `rea-agents` and `teamai-cli`,
  the order the other npm entries keep.

## Risks / Trade-offs

- The reason `cosign` was installed is not recorded; the owner chose to declare it as installed.
- Declaring an npm global means `toolchain plan` may propose its upgrades like any other entry.

## Migration Plan

Edit `catalog/tools.toml`, run `mise run check`, and confirm `toolchain reconcile` reports 9 of 9
channels agreeing once it lands.
