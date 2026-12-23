## Context

Rule 9 of the shared host admission rules: swap used below 32 GiB and memory pressure level 1.

## Goals / Non-Goals

- Goal: the gate applies the rule the catalog declares and no other.
- Non-goal: changing the declared limit or the pressure level.

## Decisions

- Compare with the declared limit only. The detail keeps the swap total, as a reading and not as a
  limit.

## Risks / Trade-offs

- A small swap file can be nearly full when an apply starts. macOS grows it on demand, and the pressure
  level, which the gate still checks, is what tells that memory is short.

## Review

One reviewer who had not seen the Change read commit `9310c7d` on 2026-12-23, found the code correct and
reported two wording points, both answered: the reason for the owner's decision, and an older
requirement that stated the limit less strictly.
