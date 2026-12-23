## ADDED Requirements

### Requirement: npm's own release age does not limit what the census lists

The census SHALL ask npm for outdated globals with `min-release-age` set to 0, in place of the value npm's
configuration holds, and SHALL judge the age itself.

#### Scenario: The newest release is an hour old

- **WHEN** `~/.npmrc` holds `min-release-age=1` and a global's newest release is an hour old
- **THEN** the census lists that release with `age_ok` false
