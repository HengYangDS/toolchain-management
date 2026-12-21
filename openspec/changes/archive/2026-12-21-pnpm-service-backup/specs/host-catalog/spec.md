## ADDED Requirements

### Requirement: A pnpm entry declares the service and backup a global may have

`tools.toml` SHALL accept `service` on pnpm entries: a table with `label` (the LaunchAgent
label), `health` (an http or https URL), `version_field` (the health response's version field)
and an optional `backup` with `command` (a non-empty list of one-line strings, `~/` resolved
against home) and `file_field` (the field naming the backup file). An unknown or missing key or
a malformed value SHALL be refused naming the entry and the field.

#### Scenario: A pnpm entry names its service

- **WHEN** a pnpm entry declares a service with its label, health URL and version field
- **THEN** the catalog loads and the plan reads the service's LaunchAgent state at run time

#### Scenario: A pnpm service names no health URL

- **WHEN** a pnpm entry's `service` table has no `health`
- **THEN** loading fails naming the pnpm channel, the entry and the field
