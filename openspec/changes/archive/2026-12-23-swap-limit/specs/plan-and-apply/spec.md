## ADDED Requirements

### Requirement: The memory gate applies the declared limits alone

The `memory` gate SHALL pass when swap used is below `preflight.max_swap_used_gib` and the memory
pressure level equals `preflight.memory_pressure_level`, whatever the swap total is, and SHALL refuse
when either reading is outside its limit or cannot be read.

#### Scenario: macOS has shrunk the swap file

- **WHEN** 1.90 of 2.00 GiB of swap is used, the declared limit is 32 GiB and the pressure level is 1
- **THEN** the gate passes

#### Scenario: Swap used reaches the declared limit

- **WHEN** 32 of 40 GiB of swap is used and the declared limit is 32 GiB
- **THEN** the gate refuses

## MODIFIED Requirements

### Requirement: Automatic gates refuse the whole apply

Before the first action, apply SHALL refuse the batch when the actor is not listed in
`execution.actors`, when the `memory` gate refuses,
when a planned upgrade is held by its catalog entry, when a `follows` target is not among the
actions, or when an upgrade is inside the release age without an advisory or exemption and
without an acknowledgement. A refused apply SHALL exit 1, list every gate's result, and change
nothing.

#### Scenario: A release is inside the age

- **WHEN** a planned upgrade's target is younger than the release age and has no advisory or
  exemption
- **THEN** apply refuses on the `age` gate and changes nothing

#### Scenario: A held tool is planned

- **WHEN** a planned upgrade's catalog entry has `hold`
- **THEN** apply refuses on the `hold` gate and changes nothing
