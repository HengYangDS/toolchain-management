## Context

The repository already carries the `[screen]` declaration from `screen-surface` (pin
`0.2.0-beta.18`). ETHOS `v0.2.0` is the first stable release after beta.18 and states that it
upgrades from beta.18; its release notes add the CLI Surface contract and no `[screen]` change.

## Goals / Non-Goals

- Goal: move this repository's ETHOS pin and lock to `0.2.0` and select its host installation,
  as the owner asked on 2026-12-23.
- Non-goal: changing `.ethos/profile.toml`, the catalog or any other repository's pin; other
  repositories' pins stay with their owning sessions.

## Decisions

- Bump the pin in `.config/mise/config.toml` and let `mise lock` regenerate the three platform
  entries of `.config/mise/mise.lock`, the same way `screen-surface` moved beta.15 -> beta.18.
- Switch `.git/ethos/runtime/CURRENT` with `ethos hook install --runtime <0.2.0 host installation>`
  so every command in this checkout runs the pinned release.

## Risks / Trade-offs

- If `0.2.0` reports a new `ethos status` gap for this repository, it is handled before landing
  (the `screen-surface` profile already satisfies beta.18's profile rules).
- Other repositories keep their own pins; no host-wide change is made.
