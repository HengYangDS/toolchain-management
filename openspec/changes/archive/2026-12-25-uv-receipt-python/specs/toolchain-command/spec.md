## ADDED Requirements

### Requirement: A uv receipt's missing interpreter does not stop the command

The uv upgrade and rollback commands SHALL pass the receipt's `python` as `--python` only while that
path exists; otherwise they SHALL leave the interpreter choice to uv, and the action's notes SHALL
say the recorded interpreter was dropped.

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

- **WHEN** the receipt's `python` path exists
- **THEN** the upgrade and rollback commands pass it as `--python`
