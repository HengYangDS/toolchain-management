## Context

See `proposal.md` for why. The whole product, of which this Change is the first of three phases,
is described in `docs/architecture/product.md`, which this Change adds; plan, apply and rollback
are later phases and are not built here.

Today two scripts read the host: `libexec/tools-manifest.py` (680 lines: catalog validation,
Brewfile generation, reconcile for nine channels) and `libexec/supply-census.py` (296 lines:
upgrades for Homebrew, uv, npm and Skills, judged against mise's `minimum_release_age`). Both are
standard-library Python with 46 unit tests that use fake runners. Two host decisions sit in their
code: the npm channel's own `npm` is excluded with a comment naming D-92, and the npm channel
resolves `npm` through `mise which`. The census also runs `brew update` for any caller.

What already exists was surveyed before building: no installed Skill, Skills-library entry or
agent-native CLI reads several package managers against one declaration, and of the five
market tools compared in `docs/architecture/product.md` none reads uv tool receipts.

## Goals / Non-Goals

**Goals:**

- The same results as the two scripts on the same host, through one installed command.
- No host path, name or decision in the engine.
- An ETHOS-governed repository with no paradigm gap.

**Non-Goals:**

- Plan, apply, receipts, rollback, advisories, preflight gates and post-batch checks (phase 2).
- Homebrew, pnpm, mas and Go changes, and discovery of unowned sources (phase 3).
- Any change to the content of the catalog beyond moving it, adding hold reasons and adding the
  command's own entry.

## Decisions

### D1. One module per package manager

`src/toolchain_management/channels/` holds one module per package manager (`homebrew` for taps,
formulae and casks; `mas`, `go`, `npm`, `uv`, `pnpm`, `mise`). Each module reads its manager for
reconcile and, where the census covers it, for the census. Shared pieces are `catalog` (load,
validate, resolve references), `process` (one command with a deadline and closed stdin, and the
JSON fetch), `requirements` (PEP 503 names, PEP 508 requirements, file URLs), `reconcile`,
`census`, `brewfile` and `cli`.

Alternative: one module per verb (`reconcile.py`, `census.py`), as the scripts are today.
Rejected because the next phase adds plan, act and rollback per channel, and a change in a
manager's output format should touch one file.

### D2. The catalog is found from a flag or one configuration file

`--catalog <dir>`, else `catalog` in `$XDG_CONFIG_HOME/toolchain-management/config.toml`.
A relative `XDG_CONFIG_HOME` is ignored, as the XDG Base Directory specification says, so the
catalog path is always absolute. A configuration file or catalog file that cannot be read or
parsed is a catalog error, named by its full path, and the command exits 2.
Alternatives: a path relative to the installed package, which a non-editable uv tool install
does not have; an environment variable, which would be a second place to look.

### D3. Host decisions are derived from the catalog

- The npm channel's own `npm` package is the channel's runtime: npm's global prefix always holds
  it. Reconcile does not compare it, and the census holds it with the reason that it moves with
  its installer. Neither names a decision number.
- The npm channel runs `mise which npm` when the catalog's mise channel declares `npm`, and the
  `npm` on `PATH` otherwise.
- The release age is read from the source `[age] source` names in `policy.toml`; the one source
  kind is `mise:<setting>`, read with `mise settings get <setting>` on each run.

### D4. Homebrew metadata is refreshed only by a declared actor

`policy.toml` declares `execution.actors = ["host-supply-chain"]`, the role that owns the host's
Homebrew. `toolchain census --actor host-supply-chain` runs `brew update` first; without a
matching actor the census reads `brew outdated` as it is and reports `refreshed: false`. The
check is declared, not cryptographic: it stops a mistaken call, not a determined one.

### D5. `hold` gives the reason; pins stay where their managers keep them

`hold = "<reason>"` is allowed on formulae, casks, npm and uv entries. The census adds the reason
to the holds it already reads (a Homebrew pin, an exact pin in a uv receipt). `pin = true` on a
formula stays, as Brewfile's own option. The reasons of today's runbook table move onto their
entries.

### D6. Brewfiles are exported, not tracked

`toolchain export brewfile | brewfile-uv` prints the files; relative wheel references become
absolute file URLs resolved against the catalog, so the Ruby helper that resolved them against
the file's directory is retired. A `~/` reference becomes an absolute URL in the exporting
user's home, where the old file expanded it when `brew bundle` read it; the export is therefore
made on the host that reads it. Alternative: keep generated copies tracked with a staleness
check. Rejected: a generated copy is a second source, and the root catalog does not admit it.

### D7. English output

Reports are in English, the shared rule for command output. The daily audit relays the report
when reconcile exits 1. The JSON names the catalog's directory under `catalog`, where the old
script's said `manifest`; no consumer reads that key.

The census reports a channel as unreadable when a command it needs fails. The old script went on
when `uv tool dir` failed and lost every receipt pin; the census now fails the uv channel
instead, so a pin is never silently missing.

### D8. Standard library only

The package needs Python 3.14 and its standard library. pytest, pytest-cov and pytest-reportlog
are development tools for ETHOS's behavior gate. The tests keep their fake runners and invented
fixtures, run under pytest, and call nothing on the host.

### D9. Wheels move with the catalog

The local wheels move to `catalog/vendor/`. Their file names stay as the wheel format requires
and are marked `linguist-vendored`. The installed `agent-reach` receipt names the old path, so
after landing the host supply-chain session reinstalls it from the same wheels and checks that
`uv pip freeze` in its environment is unchanged.

### D10. Dated history leaves the tracked tree

`supply-chain.md`, `inventory.md`, `docs/committee/`, `docs/research-2026-12-17.md`,
`docs/plan-2026-12-17.md` and `explainer/` move verbatim to
`~/projects/handoffs/toolchain-management-history/`; Git keeps their history. Three decision
records under `docs/decisions/` keep what still shapes the product: one declaration with native
channels and a read-only reconcile; Nix deferred; the product governed by ETHOS, changing host
software only after a shown plan and a yes. `upgrade-runbook.md` becomes `docs/guides/upgrade.md`
with its commands rewritten; its links to the moved history point at the evidence path.

### D11. ETHOS carriers follow the fleet

The carriers follow `local-models`: a locked mise toolchain (Python, uv, Ruff, Node, Prettier,
ETHOS) with `bootstrap`, `check` and `fix`; `.config/checks/{ruff,pytest,coverage}/`; the static
and behavior gates in `.ethos/profile.toml`; `.ethos/release.toml` naming the GitHub peer, with
the remote renamed from `origin` to `github`. Prettier runs with `--prose-wrap preserve` and
reads the root `.gitignore`, so `.prettierrc` and `.prettierignore` go. `openspec` comes from
the host, as it does for `local-models` and `symphron`; pinning it in each adopter's mise
toolchain is a fleet question for ETHOS, left out of this Change.

## Risks / Trade-offs

- [Reconcile differs from the old script] → Before landing, run both on the same host state and
  compare their per-channel results field by field.
- [A consumer still calls an old path after landing] → Migrate every consumer in the same batch
  as the landing (see Migration Plan) and search the bounded consumer roots again afterwards.
- [The installed command lags the landed source] → The non-editable install is refreshed after
  each landing; until plan and apply exist that is a manual step named in the guide.
- [Coverage gate needs more tests] → The ported tests cover each module; ETHOS's readiness run
  shows any file below the threshold before the full proof.

## Migration Plan

After the Change lands on `dev`:

1. Install the command: `uv tool install --force` from the canonical checkout, and write
   `~/.config/toolchain-management/config.toml` naming its `catalog/`.
2. Reinstall `agent-reach` from `catalog/vendor/` and compare `uv pip freeze` before and after.
3. Change the `hindsight-daily-audit` task's step 10 to `toolchain reconcile` with the same exit
   contract, through `update_scheduled_task`, and read the registry back.
4. Remove the link `~/.local/libexec/agent/supply-census.py`.
5. Send the notes session the README pointer change.
6. Run `toolchain status` and `toolchain reconcile`; both exit 0.

Rollback: the previous `dev` head still has both scripts; reinstalling them means restoring the
audit's step 10 and the link, both of which are recorded before the change.
