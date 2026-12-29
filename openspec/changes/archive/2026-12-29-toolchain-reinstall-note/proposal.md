# Proposal: Say that a landed Change needs the tool reinstalled

## Why

The `toolchain` command runs from a uv tool install of this checkout
(`~/Library/Application Support/uv/tools/toolchain-management/`), a copy rather than an editable
install. On 2026-12-29 a Change landed on `dev` and the installed command still had the previous
code until it was reinstalled with `uv tool install --force --offline ~/projects/toolchain-management`;
the same happened after each of that day's three landings.

## What Changes

- `README.md`: the sentence about the uv tool install says a Change that lands on `dev` needs
  `uv tool install --force --offline ~/projects/toolchain-management` before the command on PATH
  carries it.
- `CHANGELOG.md`: a note under Unreleased.
- No code, test or specification change (`skip_specs: true`).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

Only `README.md` and `CHANGELOG.md`.
