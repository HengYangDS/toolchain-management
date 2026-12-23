## ADDED Requirements

### Requirement: A uv receipt's cutoff hides no newer version

The census and the plan SHALL ask uv for outdated tools without the `exclude-newer` cutoff a tool's
receipt keeps.

#### Scenario: The receipt keeps a date in the past

- **WHEN** the receipt of `semble` 0.9.1 holds `exclude-newer = "2026-12-13T11:40:07Z"` and PyPI has
  0.9.2 since 2026-12-15
- **THEN** the census lists 0.9.2 with its publish time and age
