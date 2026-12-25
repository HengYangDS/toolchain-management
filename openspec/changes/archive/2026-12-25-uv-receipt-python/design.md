## Context

A uv receipt keeps `python` as the absolute path of the interpreter its tool environment was built
with. On this host Homebrew installs Python under a versioned Cellar path and removes the old one
on upgrade, so a receipt written before the upgrade points at a directory that no longer exists.
`uv tool install --force --python <missing path>` stops with exit 2.

## Goals / Non-Goals

- Goal: a plan or rollback for a uv tool whose recorded interpreter is gone still produces a
  command that runs, and its notes say the recorded interpreter was dropped and that uv chooses
  its default interpreter.
- Non-goal: rewriting the receipt path to a Homebrew alias or another host-specific location; the
  engine knows uv and nothing about this host. A receipt whose interpreter exists keeps it.

## Decisions

- One helper, `uv.receipt_python(tool)`, returns the receipt's `python` when it is an executable
  file and `None` otherwise; `uv.dropped_python(tool)` returns a recorded path that is no longer
  usable. `replay_command` and `upgrade_command` add `--python` only for a returned path, so uv
  chooses its default interpreter when the recorded one is gone.
- The planner adds a note to the action when it drops a recorded interpreter, so the plan the owner
  approves names the change; rollback does the same in its notes.
- A rollback verifies the receipt byte-identical only while the receipt's python is passed. When it
  is dropped, uv writes its own choice into the new receipt, so the rollback verifies the installed
  version, the main requirement and the pins against the saved receipt and freeze instead.
- Using the tool environment's own `bin/python` as the fallback was rejected: it is a virtual
  environment's interpreter, and whether `uv tool install --python` accepts one as the base was
  not tested.

## Risks / Trade-offs

- uv's default interpreter may be a different Python version from the one the receipt recorded. The
  plan's notes say the interpreter was dropped; the receipt after apply records what uv chose. The
  pins are resolved with the tool environment's own python before the install; if the default
  interpreter resolves a dependency differently, the apply's freeze check reports it as a failed
  verification.
- An interpreter that is an executable file but fails to run is still passed and fails as before.

## Review

One reviewer who had not seen the Change read commit f3eb825 on 2026-12-26 and reported seven
findings. The rollback check compared the receipt bytes, which a rollback without the recorded
python cannot match; it now compares the requirement and the pins, with a test. `receipt_python`
now requires an executable file and a string path, and `dropped_python` names a recorded path that
is gone. Tests cover the upgrade and rollback notes and use a temporary interpreter instead of
`/usr/bin/python3`. The Goal and Risks say what the notes do and what the verification assumes.
