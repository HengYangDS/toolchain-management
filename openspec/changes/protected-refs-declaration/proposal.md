# Declare the protected branches

## Why

`main` is the release branch and `dev` the accepted branch. Every other managed repository declares
`[protected_refs] branches = ["main", "dev"]` in `.ethos/release.toml`; this one declares only the
release mirror. ETHOS validates a declared set against the branch role policy
(`protected_branches_policy_missing`), so the declaration is the repository's own statement of the
set it protects.

## What Changes

- `.ethos/release.toml`: a `[protected_refs]` table gains `branches = ["main", "dev"]`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. Configuration only; `skip_specs: true`.

## Impact

`.ethos/release.toml` only. No runtime code, tests or publication peers change.
