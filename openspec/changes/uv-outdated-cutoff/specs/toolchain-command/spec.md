## ADDED Requirements

### Requirement: A uv receipt's own exclude-newer does not limit what is listed

The census SHALL ask uv for outdated tools with no `exclude-newer` cutoff, and the plan with the
release age, each in place of the cutoff a tool's receipt keeps.

#### Scenario: The receipt keeps a date in the past

- **WHEN** the receipt of `semble` 0.9.1 holds `exclude-newer = "2026-12-13T11:40:07Z"` and PyPI has
  0.9.2 since 2026-12-15
- **THEN** the census lists 0.9.2 with its publish time and age, and the plan moves the tool to it once
  it is past the release age
