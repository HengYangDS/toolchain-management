## ADDED Requirements

### Requirement: The memory gate applies the declared limits alone

The `memory` gate SHALL pass when swap used is below `preflight.max_swap_used_gib` and the memory
pressure level equals `preflight.memory_pressure_level`, whatever the swap total is, and SHALL refuse
when either reading fails.

#### Scenario: macOS has shrunk the swap file

- **WHEN** 1.90 of 2.00 GiB of swap is used, the declared limit is 32 GiB and the pressure level is 1
- **THEN** the gate passes

#### Scenario: Swap used reaches the declared limit

- **WHEN** 32 of 40 GiB of swap is used and the declared limit is 32 GiB
- **THEN** the gate refuses
