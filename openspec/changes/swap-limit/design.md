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
