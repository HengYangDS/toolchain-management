## ADDED Requirements

### Requirement: Command output is read with replacement for invalid UTF-8 bytes

The product SHALL decode the stdout and stderr of every command it runs as UTF-8 with
replacement for bytes that are not valid UTF-8, keeping the exit code, so a gate or an action
whose command prints such bytes still reads the host instead of raising.

#### Scenario: A gate's command prints bytes that are not UTF-8

- **WHEN** `lsof -nP -d txt` prints bytes that are not valid UTF-8 while the `in-use` gate
  reads the loaded files of a formula's keg
- **THEN** the gate receives the output with those bytes replaced, names the processes loaded
  from the keg, and the apply stops or proceeds by the gate's own rule instead of raising
