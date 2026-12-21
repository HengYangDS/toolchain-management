## ADDED Requirements

### Requirement: A uv upgrade targets the newest version the release-age window allows

`toolchain plan upgrade` SHALL resolve each uv tool it plans to move with the tool's requirement
unpinned (extras kept) under `--exclude-newer` at the release age, and SHALL take the resolved
version as the action's target. When the resolved version is the installed one, or the installed
version's PyPI upload time is within the window, the plan SHALL hold no action for that tool
instead of failing or moving it back.

#### Scenario: The newest version is younger than the release age

- **WHEN** `toolchain plan upgrade` runs with no target and `uv tool list --outdated` reports a
  newer version that the release-age window filters out, so `uv pip compile` resolves the
  installed version
- **THEN** the plan holds no action for that tool, the other tools are planned, and the command
  exits 0

#### Scenario: An allowed release sits between installed and newest

- **WHEN** the newest version is younger than the release age and an older version above the
  installed one passes the window
- **THEN** the action's target is that allowed version and its command installs the tool pinned
  to it

#### Scenario: The installed version is younger than the release age

- **WHEN** the installed version's PyPI upload time is within the window and the compile
  resolves an older version
- **THEN** the plan holds no action for that tool
