## Context

The apply gate for holds reads the catalog and cannot be acknowledged. Earlier on 2026-12-23 one
Change lifted the `hindsight-embed` hold and a second one restored it.

## Goals / Non-Goals

- Goal: install the versions the owner asked for and record them with the hold still in place.
- Non-goal: changing the hold gate, the release age or any pin the owner did not ask to move.

## Decisions

- Plan and apply with `--catalog` naming this lane's catalog while its hold is lifted, then record the
  installed versions and restore the hold before the commit. The plan's digest covers the bytes of
  that catalog, so the owner's yes is bound to it. One Change then replaces two.
- Waive the release age through the environment of the commands of this batch, not in the settings.
  The receipt keeps the owner's words.
- Watch the patched file with the existing `unchanged` check. It fails after every Hindsight upgrade
  until the patch is part of the release, and that failure is the reminder. The path names Python
  3.13; when the tool moves to another Python the old path disappears, which the check also reports.

## Risks / Trade-offs

- The batch installs versions younger than 24 hours, some of them a few hours old. The owner chose
  this for this batch only.
- Installing Hindsight replaces the locally patched `consolidator.py`. The running service keeps the
  patched code until the memory-ops session patches the new file and restarts it.
