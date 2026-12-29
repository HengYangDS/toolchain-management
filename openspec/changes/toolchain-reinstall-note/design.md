# Design

## Context

`toolchain` on PATH is `~/.local/bin/toolchain` → `~/Library/Application Support/uv/tools/toolchain-management/bin/toolchain`,
a uv tool installed from the checkout by directory requirement; `uv-receipt.toml` records
`directory = "/Users/yheng/projects/toolchain-management"`. The installed package is a copy: code
that lands on `dev` is not visible to the command until it is reinstalled.

## Goals / Non-Goals

- Goal: the README tells a reader that a landed Change needs the reinstall, with the command.
- Non-goal: adding a check or automation that reinstalls the tool.

## Decisions

- Put the note where the README already names the uv tool install, in one sentence.

## Risks / Trade-offs

- The note is prose; it does not enforce anything.

## Review

No independent review is required: one README sentence and one CHANGELOG line.
