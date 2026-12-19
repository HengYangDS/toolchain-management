## ADDED Requirements

### Requirement: Plan and gate settings are declared in the policy

`policy.toml` SHALL accept `age.advisories` (sources among the known advisory sources),
`execution.state_dir` (one line), and a `[preflight]` table with `max_swap_used_gib` (a positive
number), `memory_pressure_level` (an integer), `host_admission_dir` (one line),
`proof_bound_tools` and `coordinate` (lists of tool keys). A `[preflight]` table missing any of
the five keys, or holding an unknown key, SHALL be refused naming the table and the keys.

#### Scenario: A policy with an incomplete preflight

- **WHEN** `policy.toml` has a `[preflight]` table missing `host_admission_dir`
- **THEN** loading fails naming the missing keys and the command exits 2

#### Scenario: An unknown advisory source

- **WHEN** `age.advisories` names a source other than the known ones
- **THEN** loading fails naming the field

### Requirement: Post-batch checks are declared in the policy

`[[checks]]` entries SHALL each have a `kind` of `http` (with a `url` and no `paths`) or
`unchanged` (with a non-empty `paths` list and no `url`) and a non-empty `when` list of tool-key
patterns. Any other key, kind or type SHALL be refused naming the check.

#### Scenario: A check with an unknown kind

- **WHEN** a `[[checks]]` entry's `kind` is neither `http` nor `unchanged`
- **THEN** loading fails naming the check

### Requirement: Plan fields are declared on catalog entries

`tools.toml` SHALL accept `owner_exempt` on uv and mise entries, `moves_with` on uv entries as a
list of non-empty strings, `follows` on npm entries as `<channel>:<name>` naming a declared tool,
and `allow_scripts` on npm entries. A `follows` naming an undeclared tool SHALL be refused.

#### Scenario: An npm entry follows an undeclared tool

- **WHEN** an npm entry's `follows` names a tool that is not declared in the named channel
- **THEN** loading fails naming the entry and the target
