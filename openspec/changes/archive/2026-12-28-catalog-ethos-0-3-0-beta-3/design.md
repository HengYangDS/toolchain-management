## Context

ETHOS published `v0.3.0-beta.3` as a pre-release on 2026-12-28 (release head `0c8543b50693`).
The ETHOS release session asked this session to install it with mise for acceptance and to set
the global mise selection. After the owner said 「确认执行」, `mise lock --global
github:HengYangDS/ethos@0.3.0-beta.3` locked the release and `mise use -g
github:HengYangDS/ethos@0.3.0-beta.3` updated `~/.config/mise/config.toml` and checked 21 lock
targets. The catalog still declared `0.3.0-beta.2`, so `toolchain reconcile` would report the
mise channel differing.

## Goals / Non-Goals

- Goal: the catalog records the global mise tool's requested version the host now has.
- Non-goal: changing the host; `mise use -g` was the change. Moving this repository's own
  `.config/mise/config.toml` pin and the other governed repositories' pins belongs to R-68 and
  each repository's own process.

## Decisions

- Record the exact requested version `0.3.0-beta.3`, as the `npm` entry records `12.2.3`: the
  global config asks for that version, and reconcile compares the request with the declared
  version.

## Risks / Trade-offs

- The global tool is a pre-release while 0.2.0 is the newest stable release; the owner chose to
  move the global selection to it with 「确认执行」.

## Review

No independent review is required: the Change edits one catalog line and changes no code.
