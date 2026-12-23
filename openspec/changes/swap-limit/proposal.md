## Why

The memory gate takes the smaller of the declared 32 GiB and 80% of the swap total. The owner replaced
the 80% cap in host admission rule 9 with the absolute limit on 2026-12-21, because macOS shrinks the
total when swap is idle and the cap shrinks with it. The gate says it applies rule 9 but kept the cap.
On 2026-12-23 the total read 2.00 GiB, so the gate would have refused an apply from 1.60 GiB used.

## What Changes

- The memory gate compares swap used with `preflight.max_swap_used_gib` alone. The memory pressure
  level is still required.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `plan-and-apply`: the swap limit is the declared number, whatever the swap total.

## Impact

`gates.py`, its test and the changelog.
