## ADDED Requirements

### Requirement: The global mise tools are read from the root directory

The mise channel SHALL list the global tools with `mise -C / ls --global --json`, so a tool
that the caller's directory also pins in its own mise config is still reported as a global tool.

#### Scenario: The caller's directory pins the same global tool

- **WHEN** `github:HengYangDS/ethos@0.3.0-beta.1` is the global mise tool and is also pinned by
  the mise config of the directory `toolchain reconcile` runs in
- **THEN** the mise channel lists it with `mise -C / ls --global --json` and compares it with
  the catalog like any other global tool
