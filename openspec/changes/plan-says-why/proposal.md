## Why

Two faults showed in the upgrade batch of 2026-12-24:

- A plan for nine named items held eight actions and said nothing about the ninth. npm hides a version
  younger than its own release age, so `npm:hyperframes` had nothing to move to, and the report did
  not say so.
- The `app-running` gate refused Orca after its app had quit. Orca keeps its terminals in a
  background process that runs from its own copy outside `/Applications`, and that process names the
  app only in its arguments.

## What Changes

- A plan names each target of the request that it does not move, with the reason, in the place that
  already holds the reasons for uv tools.
- The `app-running` gate compares the bundle with each process's own executable instead of its whole
  command line.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `plan-and-apply`: the report explains a named target that does not move, and the `app-running`
  gate reads executables.

## Impact

`plan.py`, `gates.py`, their tests, the upgrade guide, DR-0004, DR-0005 and the changelog. The plan's digest
does not change, because the reasons stay outside it.
