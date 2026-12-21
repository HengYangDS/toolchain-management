## ADDED Requirements

### Requirement: A uv install names one package and passes extra requirements with --with

`toolchain plan upgrade` and `toolchain plan rollback` SHALL pass a uv tool's own requirement
as the single package argument of `uv tool install` and every further requirement of its
receipt as `--with <requirement>`, the tool's own requirement first even when the receipt
lists another first.

#### Scenario: A receipt holds a with requirement

- **WHEN** the receipt lists `hindsight-embed==1.3.3` and `hindsight-api==1.3.3` and the plan
  upgrades or rolls back the tool
- **THEN** the install command is `uv tool install --force hindsight-embed==1.3.3 --with
hindsight-api==1.3.3 ...` and uv accepts it

#### Scenario: The tool's own requirement is not first in the receipt

- **WHEN** the receipt lists a `with` requirement before the tool's own
- **THEN** the command names the tool's own requirement first and the other with `--with`
