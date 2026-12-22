## Why

An independent review of the five uv Changes (process-output-decoding, uv-age-window,
uv-moves-with, uv-with-requirements, rules-and-guide) found that the release-age window can
move a tool back when the installed version's PyPI upload time cannot be read, that a
`--package` request is silently dropped when the compile resolves the tool to its installed
version, that a package-only upgrade's catalog follow-up claims `==<target>` although the
receipt keeps its own specifier, that a carried package missing from the compile output keeps
its old pin, and that the guide still says the follow-up covers mise entries only. Four test
gaps were named with them.

## What Changes

- `_plan_uv` moves a tool only when the installed version's upload time is read and outside the
  window; otherwise it holds with no action.
- When the compile resolves the tool to its installed version and the request names
  `--package`s, the plan resolves again from the receipt's own requirements and moves only the
  named packages.
- A carried package must appear in the compile output as `name==<version>`; otherwise the plan
  fails with a PlanError.
- `uv.catalog_followup` takes `spec` from the main requirement the receipt will hold: `==<target>`
  when the tool moved, the receipt's own specifier otherwise, or null when it has none.
- `docs/guides/upgrade.md` states that the follow-up covers mise and uv entries and that apply
  never writes the catalog.
- Tests for the unknown upload time, the package-only fallback, the range pin, a carried
  package absent from the compile output, the package-only follow-up spec, the uv rollback
  `--with` command and the apply report's uv follow-up line.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `plan-and-apply`: the uv release-age window, moves-with, `--with`, and catalog follow-up
  requirements.

## Impact

`src/toolchain_management/plan_upgrade.py`, `src/toolchain_management/channels/uv.py`,
`src/toolchain_management/apply.py`, `tests/test_plan.py`, `tests/test_apply.py`,
`docs/guides/upgrade.md`, `CHANGELOG.md` and the plan-and-apply specification.
