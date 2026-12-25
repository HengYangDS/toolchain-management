## Why

The `uv-receipt-python` Change passes a receipt's `python` as `--python` only when it is an
executable file. Two uv receipts on this host record a version request instead of a path: `glmocr`
has `python = "3.12"` and `hindsight-embed` has `python = "3.13"`. The Change would drop those
requests and let uv choose its default interpreter, 3.14, for an upgrade of either tool.

## What Changes

- A receipt's `python` that is not an absolute path is a uv python request and is passed as
  recorded. Only an absolute path is checked as an executable file, and only an unusable absolute
  path is dropped and named in the notes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `toolchain-command`: a uv receipt's python is passed while it is usable, whether it is a version
  request or an existing executable file.

## Impact

`channels/uv.py` and its tests. The plan and rollback notes of `uv-receipt-python` now name only a
recorded absolute path that is gone.
