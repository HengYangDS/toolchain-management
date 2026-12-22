## Why

ETHOS R-65 (Screen Surface) requires every governed repository to declare, under `[screen].modules`
in `.ethos/profile.toml`, the exact modules that write standard output or standard error. The ETHOS
scan of this repository (`d114c37`) reports two gaps in `src/toolchain_management/cli.py`,
`screen-output` and `structured-logging`, because no screen module is declared yet. The profile
accepts the `[screen]` section only from `0.2.0-beta.18`, the first release carrying R-65; the
pinned `0.2.0-beta.15` rejects it as `repository_profile_invalid`.

## What Changes

- `.config/mise/config.toml` moves the ETHOS pin from `0.2.0-beta.15` to `0.2.0-beta.18`, and
  `.config/mise/mise.lock` records the beta.18 assets, so the repository's own ETHOS reads
  `[screen]`.
- `.ethos/profile.toml` declares the module that writes the command's screen streams:
  `[screen] modules = ["src/toolchain_management/cli.py"]`. The command's output stays what the
  `toolchain-command` spec states: one JSON object with `--json` or one short text report, and
  errors on standard error.
- No product behavior, catalog entry or command contract changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change is repository configuration only, so its `.openspec.yaml` sets
`skip_specs: true`.

## Impact

`.config/mise/config.toml`, `.config/mise/mise.lock` and `.ethos/profile.toml`.
