## Context

`uv tool install --python` takes a path or a request such as `3.12`. A receipt's `python` can hold
either: `glmocr` and `hindsight-embed` on this host record `"3.12"` and `"3.13"`, every other
receipt that records one holds an absolute path. `uv.receipt_python` from `uv-receipt-python`
requires an executable file, so it reads `"3.12"` as gone.

## Goals / Non-Goals

- Goal: a version request recorded in a receipt reaches `--python` unchanged; an absolute path is
  passed only while it is an executable file, as `uv-receipt-python` decided.
- Non-goal: checking that the version a request names is installed; uv resolves the request and
  reports its own failure.

## Decisions

- `uv.receipt_python` returns a non-empty string that is not an absolute path as it is. An absolute
  path is returned only when it is an executable file.
- `uv.dropped_python` names only an absolute path that is not usable, so the notes of a plan or a
  rollback do not claim a version request was dropped.
- A relative path such as `bin/python` is not a uv request in practice; it is treated as a request
  and passed as recorded, which is what the code before `uv-receipt-python` did. A value starting
  with `~` is passed as recorded too: the command runs without a shell, so uv would not expand it
  either way, and no receipt on this host records one. A blank value is not usable.

## Risks / Trade-offs

- A receipt that records a request naming a version no longer installed fails in uv at apply time,
  as it did before `uv-receipt-python`.
- A rollback of a tool whose receipt records a request still compares the receipt bytes. That
  assumes uv writes the request back as recorded; the receipts of `glmocr` and `hindsight-embed`,
  both installed with such a request, hold `"3.12"` and `"3.13"`.

## Review

One reviewer who had not seen the Change read commit e2964c3 on 2026-12-26 and reported five
findings and one confirmation. Tests now check the value passed after `--python`, cover the
rollback command and a blank value, and the notes and changelog say a recorded path is not an
executable file rather than that it is gone. The design states the `~` and request-rollback
choices. The OpenSpec MODIFIED requirement matches the baseline title and keeps its scenarios.
