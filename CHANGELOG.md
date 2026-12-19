# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/), and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- The `toolchain` command with the verbs `status`, `reconcile`, `census` and `export`, each report
  also as JSON, reading the host against the catalog.
- `catalog/policy.toml`: the source of the release age, the actors who may refresh Homebrew, and
  the owners of the software the catalog does not declare.
- `hold` on formula, cask, npm and uv entries: the reason the census gives for a version kept
  back.
- ETHOS governance, with the locked mise toolchain and the `bootstrap`, `check` and `fix` tasks.
- `toolchain plan upgrade|rollback` and `toolchain apply`: plan, digest-bound apply, gates, receipts
  with the before state, per-action verification, post-batch checks and catalog follow-up for uv
  tools, npm globals and mise global tools. `apply` never rolls back by itself.
- `catalog/policy.toml` accepts `age.advisories`, `execution.state_dir`, `[preflight]` and
  `[[checks]]`; `tools.toml` accepts `owner_exempt`, `moves_with` on uv, and `follows` and
  `allow_scripts` on npm entries.

### Changed

- The declaration and the local wheels moved to `catalog/`; relative paths in it resolve against
  that directory.
- Brewfiles are printed by `toolchain export` with absolute wheel URLs, instead of being tracked.
- Reports are in English.

### Removed

- The scripts `libexec/tools-manifest.py` and `libexec/supply-census.py`, replaced by the command.
- The census's Skills channel; Skills are owned by their own session.
- The dated host record, the inventory, the 2026-12-17 committee papers, research, plan and
  explainer, kept as local evidence; their lasting decisions are records under `docs/decisions/`.
