## MODIFIED Requirements

### Requirement: A uv receipt's missing interpreter does not stop the command

The uv upgrade and rollback commands SHALL pass the receipt's `python` as `--python` while it is
usable: a recorded value that is not an absolute path is a uv python request and is passed as
recorded, and an absolute path is passed only while it is an executable file. For an unusable
absolute path they SHALL leave the interpreter choice to uv, and the action's notes SHALL name the
dropped path.

#### Scenario: The receipt records a version request

- **WHEN** the receipt of `hindsight-embed` records `python = "3.13"`
- **THEN** the upgrade and rollback commands pass `--python 3.13` and the notes name no dropped
  interpreter

#### Scenario: The receipt records a removed Cellar interpreter

- **WHEN** the receipt of `openevolve` 0.4.1 records
  `/opt/homebrew/Cellar/python@3.14/3.14.10/.../python3.14` and that path no longer exists
- **THEN** the upgrade command has no `--python` argument, the action's notes name the dropped
  path, and uv chooses its default interpreter

#### Scenario: A rollback drops a removed interpreter

- **WHEN** the saved receipt records an interpreter that no longer exists
- **THEN** the rollback command has no `--python` argument, its notes name the dropped path, and
  its verification compares the requirement and the pins with the saved receipt and freeze rather
  than the receipt bytes

#### Scenario: The receipt records an interpreter that exists

- **WHEN** the receipt's `python` path exists as an executable file
- **THEN** the upgrade and rollback commands pass it as `--python`
