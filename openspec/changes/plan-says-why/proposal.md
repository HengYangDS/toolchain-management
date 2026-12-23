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
- An npm global, formula or cask that is declared but not installed is refused when it is named, as
  the other channels do.
- The `app-running` gate refuses for a process that runs a program or a script from the bundle, or
  has loaded a file from it, and no longer for one that names the bundle in a later argument.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `plan-and-apply`: the report explains a named target that does not move, and the `app-running`
  gate tells a process of the app from one that names it.

## Impact

`plan.py`, `plan_upgrade.py`, `plan_homebrew.py`, `gates.py`, their tests, the upgrade guide, DR-0004, DR-0005 and the changelog. The plan's digest
does not change, because the reasons stay outside it.
