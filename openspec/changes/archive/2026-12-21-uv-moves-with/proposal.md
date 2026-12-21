## Why

On 2026-12-21 the owner asked to upgrade `uv:playwright` and `uv:hindsight-embed`. The plan for
`uv:hindsight-embed` 1.3.2 -> 1.3.3 left its `moves_with` package `hindsight-api` at 1.3.2: the
receipt lists `hindsight-api==1.3.2` as a requirement of its own, and `uv pip compile`'s `-P` only
relaxes pins from the previous output file, not an exact `==` pin in the compile input. The
catalog declares the pair moves together (`moves only when the owner asks, with hindsight-api`),
and the entry's `hold` blocks `apply` until the owner's ask lifts it.

## What Changes

- `_plan_uv` drops an exact `==` pin on every receipt requirement whose package is named by the
  tool's `moves_with` or by `--package`, so the compile can resolve it under the release-age
  window; the install command pins each carried package to the version the compile resolved.
- `uv.upgrade_command` takes the resolved pins of the carried packages; `uv.exact_pin` names an
  exact receipt pin.
- `catalog/tools.toml`: the `hold` on `hindsight-embed` is lifted for the owner's asked upgrade;
  its `spec` and `with` stay at 1.3.2 until the upgrade lands and a follow-up Change moves them.
- `docs/guides/upgrade.md`: a catalog `hold` is a gate, lifted by a Change before the plan and
  restored after the apply.
- A plan-and-apply requirement for carried packages and two scenarios.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `plan-and-apply`: a uv move carries its named packages past an exact receipt pin.

## Impact

`src/toolchain_management/plan_upgrade.py`, `src/toolchain_management/channels/uv.py`,
`tests/test_plan.py`, `tests/test_plan_helpers.py`, `catalog/tools.toml`,
`docs/guides/upgrade.md`, `CHANGELOG.md` and the plan-and-apply specification.
