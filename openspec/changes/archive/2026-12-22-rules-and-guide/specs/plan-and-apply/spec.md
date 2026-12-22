## ADDED Requirements

### Requirement: A uv upgrade records the catalog follow-up it leaves

A uv upgrade action SHALL carry a `catalog_followup` naming the `spec` (`==<target>`) and the
`with` list the receipt will hold after the install, when the catalog's declared requirement or
`with` list differs from them; when the catalog already declares the same requirement and
`with` list, `catalog_followup` SHALL be null. `toolchain apply` SHALL print the follow-up and
SHALL NOT write the catalog.

#### Scenario: A uv entry with no spec gains a pinned receipt

- **WHEN** the catalog declares `graphifyy` with `extras = ["mcp", "sql"]` and no `spec`, and
  the plan moves it to 0.9.132
- **THEN** the action's `catalog_followup` is `spec = "==0.9.132"` with the receipt's `with`
  list, and the apply report prints it

#### Scenario: The catalog already matches the receipt

- **WHEN** the catalog declares `spec = "==2.0.0"` and the plan moves the tool to 2.0.0 with
  the same `with` list
- **THEN** the action's `catalog_followup` is null
