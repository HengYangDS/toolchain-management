## Context

A uv receipt keeps the `--exclude-newer` of its install, as a date or as a span such as `PT24H`.
`uv tool list --outdated` honours it.

## Goals / Non-Goals

- Goal: the census lists the newest release of every tool, with its age, and the plan considers every
  tool that has a newer release past the release age.
- Non-goal: installing anything younger than the release age. The compile and the install still pass
  the release age to uv.

## Decisions

- Set `UV_EXCLUDE_NEWER` for the listing only: `0h` for the census, the release age for the plan. Run on this host on 2026-12-23 with uv 0.14.0, it
  listed `arize-phoenix`, `hindsight-embed` and `semble` beside `repowise`, and the same command
  without it listed only `repowise`. A comparison of every tool PyPI has with its newest release there found no other one.
- Read the listing in one place. The census repeated the command and the parsing of `outdated`.
- Asking PyPI for each tool was rejected: uv already does it, with each tool's index settings.

## Risks / Trade-offs

- An `exclude-newer-package` entry in a receipt still hides releases, because uv ranks it above the
  environment. No receipt on this host has one.
- The plan does not mention a tool whose only newer release is younger than the release age; the
  census does.

## Review

One reviewer who had not seen the Change read commit `3c9a1f6` on 2026-12-23 and reported six
findings. The first version asked with `0h` for the plan too, which let a yanked or pre-release
installed version be planned back to an older one in more cases; the plan now asks with the release
age. The others corrected a held reason, the guide's command and statements in these documents.
