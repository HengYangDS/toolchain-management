# Change: process-output-decoding

## Why

The first real Homebrew batch through `toolchain apply` (plan `be8061cd`, 2026-12-21 19:27:51)
crashed in the `in-use` gate before any action ran: `lsof -nP -d txt` printed bytes that are not
valid UTF-8, and the shared command runner decodes child output as strict UTF-8, so Python
raised `UnicodeDecodeError` while reading the output. No formula changed; the multica daemon
was stopped and started again around the crash. A gate that cannot read a command's output
cannot judge the host, and an action's output with such bytes would crash apply the same way.

## What Changes

- `process.run` decodes the command's stdout and stderr as UTF-8 with replacement for bytes
  that are not valid UTF-8, so every reader of a command's output (gates, verification, apply
  runs, reconcile and census reads) receives text instead of raising.
- The plan-and-apply spec says the product reads the output of its commands that way.
- Tests: a command that writes invalid bytes to stdout and stderr is read with the replacement
  character and its exit code kept.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `plan-and-apply`: the output of commands the product runs is read with replacement for
  invalid UTF-8 bytes.

## Impact

- `src/toolchain_management/process.py`, `openspec/changes/process-output-decoding/specs/plan-and-apply/spec.md`,
  `tests/test_process.py`, `CHANGELOG.md`.
- The installed `toolchain` uv tool is reinstalled after the Change lands, and the approved
  Homebrew plan `be8061cd` is applied again.
