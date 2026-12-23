## MODIFIED Requirements

### Requirement: Publish times come from each channel's origin

A Homebrew publish time SHALL be the time the version Homebrew offers on this host reached its tap:
the merge time of the pull request, else the commit time, of the newest commit to the formula or
cask file as of the tap commit Homebrew's metadata was read from. A uv publish time SHALL be the
PyPI upload time, and an npm one the registry time, of the newest version.

#### Scenario: A commit merged a day after it was written

- **WHEN** a formula's newest commit was authored yesterday and its pull request merged today
- **THEN** the census takes today's merge time as the publish time

#### Scenario: A later version reaches the tap after the metadata was read

- **WHEN** Homebrew's metadata offers 2.100.31 and the tap has since taken 2.100.33
- **THEN** the publish time is the time 2.100.31 reached the tap

#### Scenario: The file changed again without a new version

- **WHEN** a formula's bottle was rebuilt after its version reached the tap
- **THEN** the publish time is the time of the rebuild, so the version is never shown as older than
  the file Homebrew installs from
