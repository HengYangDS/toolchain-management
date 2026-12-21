## ADDED Requirements

### Requirement: A uv move carries its named packages past an exact receipt pin

When `toolchain plan upgrade` moves a uv tool or names packages with `moves_with` or
`--package`, the compile input SHALL replace an exact `==` pin on each named package with its
unpinned requirement (extras kept), and the install command SHALL pin that package to the
version the compile resolved.

#### Scenario: A with-package pinned in the receipt moves with the tool

- **WHEN** the receipt pins `beta==1.0.0` as a requirement, the catalog declares
  `moves_with = ["beta"]`, and `beta` 1.1.0 passes the release age
- **THEN** the compile input names `beta` without a pin, the closure lists `beta` 1.0.0 -> 1.1.0,
  and the install command requires `beta==1.1.0`

#### Scenario: A named package pinned by a range keeps its range

- **WHEN** the receipt requirement for a named package is a range such as `<2` rather than an
  exact pin
- **THEN** the compile input and the install command keep the requirement as written
