## Why

This repository declares the host's user-level software in `tools.toml` and checks it with two
scripts, but every upgrade is still a session reading a runbook and typing commands by hand, and
the rules a session must remember (the release age, the pins, who may run Homebrew) live in prose.
The owner approved on 2026-12-19 a design that turns the repository into a product governed by
ETHOS; this Change is its first phase: adoption, the paradigm, and a read-only `toolchain`
command that replaces the two scripts.

## What Changes

- **BREAKING** One command, `toolchain`, installed as a uv tool from this repository, replaces
  `libexec/tools-manifest.py` and `libexec/supply-census.py`. Its verbs `status`, `reconcile`,
  `census` and `export` are read-only, and each prints JSON with `--json`.
- **BREAKING** The host's declarations move from the root `tools.toml` to `catalog/tools.toml`,
  with the local wheels a uv entry names under `catalog/vendor/`, and the host's policy (where
  the release age is read, who may refresh shared package-manager state, and the sources owned
  elsewhere) to `catalog/policy.toml`. The engine in `src/toolchain_management/` holds no host
  path, name or decision; the two it holds today (the npm runtime's exclusion and which `npm`
  runs) are derived from the catalog.
- **BREAKING** The root `Brewfile` and `Brewfile.uv` are no longer tracked; `toolchain export
  brewfile | brewfile-uv` prints them.
- **BREAKING** The census drops its `skills` channel: Skills belong to the SKILLS session and are
  listed under the sources owned elsewhere.
- **BREAKING** The census runs `brew update` only for an actor the policy declares; any other
  caller reads Homebrew's metadata as it is, and the result says so.
- Catalog entries in the census's channels gain `hold`, the reason census reports for a version
  kept back. Plan and apply, and the keys they need, come in the next phase.
- `toolchain status` reports the catalog's validity, a reconcile summary, and every source of
  host software that the catalog does not manage, with its owner.
- ETHOS adoption is completed: `dev`, `main` and `candidate/dev`, signed Conventional Commits,
  the paradigm's carriers (`CONTRIBUTING.md`, `CHANGELOG.md`, `VERSION`, `.editorconfig`,
  `.gitattributes`, front matter, kebab-case names), a locked mise toolchain with `bootstrap`,
  `check` and `fix`, `pyproject.toml` with `uv.lock`, the checks' carriers under
  `.config/checks/`, and `.ethos/release.toml` naming the GitHub peer.
- Dated history leaves the tracked tree: `supply-chain.md`, `inventory.md`, the committee
  originals, the research and plan of 2026-12-17 and the Nix explainer move verbatim to local
  evidence. The decisions they hold that still shape the product become decision records under
  `docs/decisions/`; the reasons for each hold move onto the catalog entry they govern.
- `upgrade-runbook.md` moves to `docs/guides/upgrade.md` with its commands rewritten to the new
  command; its procedure is unchanged in this phase.

## Capabilities

### New Capabilities

- `host-catalog`: the declared host software and policy, its schema, its validation, and the
  rule that host decisions are configuration.
- `toolchain-command`: the read-only verbs, their output and exit codes, and the census's age
  and hold judgement.

### Modified Capabilities

None.

## Impact

- Consumers of the old scripts: the `hindsight-daily-audit` scheduled task (step 10), the link
  `~/.local/libexec/agent/supply-census.py`, and the notes repository's README, which the notes
  session owns. Each is migrated when this Change lands; until then the old scripts on `dev`'s
  base keep working.
- Python: the package needs Python 3.14 and the standard library only; pytest and its plugins
  are development tools for the proof.
- No host software is installed, upgraded or removed by this Change, and the new command cannot
  do so.
