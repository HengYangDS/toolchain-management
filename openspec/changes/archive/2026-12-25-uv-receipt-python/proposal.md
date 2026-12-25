## Why

On 2026-12-26 the `uv:openevolve` upgrade failed at the first action with `exit 2: No interpreter
found at path /opt/homebrew/Cellar/python@3.14/3.14.10/.../python3.14`, so the other eleven actions
of the plan never ran. The tool's `uv-receipt.toml` records the interpreter of its install by a
Cellar path with the version in it, and Homebrew had removed that version. `uv.replay_command` and
`uv.upgrade_command` passed the recorded path to `uv tool install --python` without asking whether
it still exists.

## What Changes

- A uv command passes `--python` from the receipt only while that interpreter exists. When it is
  gone, the command leaves the choice to uv, and the plan or rollback says so in its notes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `toolchain-command`: a uv receipt whose interpreter is gone no longer stops the upgrade or the
  rollback.

## Impact

`channels/uv.py`, `plan_upgrade.py`, `plan_rollback.py`, their tests and the upgrade guide. The
new receipt records the interpreter uv chose. Nothing else about a uv action changes.
