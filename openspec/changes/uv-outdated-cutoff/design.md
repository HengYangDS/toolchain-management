## Context

A uv receipt keeps the `--exclude-newer` of its install, as a date or as a span such as `PT24H`.
`uv tool list --outdated` honours it.

## Goals / Non-Goals

- Goal: every newer version PyPI has is listed, with its age.
- Non-goal: installing anything younger than the release age. The compile and the install still pass
  the release age to uv.

## Decisions

- Set `UV_EXCLUDE_NEWER=0h` for the listing only. Run on this host on 2026-12-23 with uv 0.14.0, it
  listed `arize-phoenix`, `hindsight-embed` and `semble` beside `repowise`, and the same command
  without it listed only `repowise`. A comparison of every tool PyPI has with its newest release there found no other one.
- Read the listing in one place. The census repeated the command and the parsing of `outdated`.
- Asking PyPI for each tool was rejected: uv already does it, with each tool's index settings.

## Risks / Trade-offs

- A release minutes old is listed. The census shows its age and the plan holds the tool.
