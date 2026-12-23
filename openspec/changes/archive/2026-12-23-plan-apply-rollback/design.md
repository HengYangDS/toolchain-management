## Context

See `proposal.md` for why. The product design (`docs/architecture/product.md`) fixes the
plan-and-apply contract: a plan is bound to its digest, apply re-plans and refuses a stale plan,
gates refuse the whole batch before the first action, a receipt holds the before state, each
action is verified, checks run after the batch, and apply never rolls back by itself. This Change
builds that contract for uv, npm and mise.

## Goals / Non-Goals

**Goals:**

- One upgrade and its rollback per channel (uv, npm, mise) through `plan` and `apply` on this
  host, with the rollback restoring the saved receipt or config byte for byte.
- No host decision in the engine: every threshold, path, pattern and actor is read from
  `catalog/policy.toml` or `catalog/tools.toml`.

**Non-Goals:**

- Install and uninstall, Homebrew formulae and casks, pnpm, mas, Go tools and taps, `service`
  restarts and discovery of unowned sources (phase 3).
- Apply writing the catalog; it prints the follow-up edit instead.

## Decisions

### D1. Channel helpers stay in the channel modules

Each channel module owns the commands and parsers for its own package manager: uv's receipt
options, replay, upgrade and compile commands, pin parsing; npm's installed list, prefix and
install command; mise's rows, latest, global config, excludes and publish time. `plan` builds
actions from them; `apply` reads the host back through them.

### D2. The digest covers inputs and actions, not time

`digest` is the SHA-256 of the canonical JSON (sorted keys, no spaces) of `request`, the two
catalog file hashes, `observations` and `actions`. Creation time and gate results stay outside
it. Each action stores the target's `published` time (stable) instead of `age_ok` (depends on
now), so a plan shown before a release crosses the age does not become stale when it does; the
gate computes the age at apply time. Compile artifacts live under
`<state_dir>/plans/work/<sha256(request)[:16]>/` with deterministic names, so the install command
string is the same on every re-plan of the same request.

### D3. uv upgrade is compile, then install with pins as constraints

`uv pip compile` of the receipt's requirements (the main requirement replaced by
`name[extras]==target`) with the previous freeze as its output and `-P` for each moving package
resolves the closure while keeping every other pin; its options come from the receipt with the
age window (`--exclude-newer <age>h`) replacing any `exclude-newer` key. The pins file becomes
`--constraints` of `uv tool install --force`, and the receipt's `python`, `overrides` and other
options are passed back. Verify checks the installed version, that `uv pip freeze` equals the
pins, and that the new receipt's main requirement is the planned one.

### D4. uv rollback replays the saved receipt; some receipts cannot be byte-exact

A saved receipt with `constraints` and its freeze replays to the same bytes: requirements,
constraints file, overrides file, `--python` and each option mapped to its flag. A receipt
without constraints (for example a plain `graphifyy[mcp,sql]` install) cannot be restored byte
for byte, because replay resolves the newest versions of whatever its requirement does not pin;
the rollback plan says so in a note. A receipt with an absolute `exclude-newer` timestamp is
replayed with that timestamp, which differs from the relative span uv now records.
Installing from a receipt that lacked `--python` also lacks it on replay; the tool's recorded
interpreter is kept by not passing `--python`, so the receipt keeps its shape.

### D5. mise and npm are simpler because they keep less state

An npm global is one version: upgrade installs `name@target`, rollback installs `name@previous`;
`--allow-scripts <name>` is passed only when the catalog entry sets `allow_scripts`. A mise tool
is a requested version in the global config: upgrade runs `mise use --global name@<latest or
target>`, rollback requests the saved `requested_version`, or the saved installed version when
that request was `latest` (requesting `latest` again would resolve the new latest); verify reads
rows back and, for rollback, compares the installed version and, unless the request was `latest`,
the config file's SHA-256 with the saved copy. A mise tool whose publish time
cannot be read (a core tool with no GitHub or npm source) gets no `published` value and fails the
age gate unless exempted or acknowledged.

### D6. Gates are evaluated in a fixed order and report every gate

Order: actor, memory, hold, follows, age, in-use, proof-bound, coordinate. Every gate returns a
result even after an earlier one failed, so the owner sees everything that stands in the way.
The actor gate is a declared name in `execution.actors`, not a cryptographic identity, as the
phase-1 census actor already is. Advisory lookups (OSV for the PyPI and npm ecosystems) run at
plan time only for targets that fail the age; their ids are stored in the action and let the age
gate pass. A failed lookup leaves the age gate failing with a note.

### D7. apply never rolls back and never writes the repository

On the first failed command or failed verify, later actions stay `not_run` and checks do not
run. A failed check sets `check_failed` and the report names the rollback plan. Apply writes
`plan.json`, `before/` copies and `receipt.json` under `<state_dir>/receipts/<id>/` (id is the
UTC start time plus the digest prefix) and updates `receipt.json` after each action, so an
interrupted run still leaves what ran. The catalog follow-up (a mise entry pinned to an exact
version) is printed, not written.

## Risks / Trade-offs

- A uv tool installed without pins cannot be rolled back byte for byte through the product; the
  plan states it and the saved receipt and freeze are still kept in the receipt folder.
- `pgrep -f` on a tool's directory can match a shell or editor that merely mentions the path,
  which makes `in-use` refuse more often than strictly needed; `--ack in-use` is the escape and
  is recorded.
- Live rehearsal needs a real outdated candidate in each channel; mise has none at build time.

## Migration Plan

Land through ETHOS, publish to GitHub, reinstall the installed `toolchain` uv tool from the
accepted checkout, add `~/.local/state/toolchain-management` to the backup sources, then run the
three channel rehearsals: `plan upgrade`, present the plan, apply after the owner's yes, then
`plan rollback` and apply, comparing the receipt or config bytes.

## Review answers

An independent review of the whole change (a fresh read-only session, 2026-12-19) found four
must-fix, twelve should-fix and four nice-to-have items. The must-fix and should-fix items are
fixed in the change, with these design-level answers:

1. Rollback read the saved files from `before/`, where apply writes them, and recorded each
   action's `state` from its before state.
2. `mise.global_config` lists from the home directory, so a project `mise.toml` is never taken
   for the global config.
3. A mise rollback of a `latest` entry asks for the saved version (D5); the spec delta says so.
4. `apply` writes `receipt.json` with every action `not_run` before the first command, updates
   it after each action with that action's own start and finish times, keeps `catalog_followup`
   for every action that ran, turns a malformed plan and a verify error into reported failures
   instead of a traceback, and records the npm rollback's fresh observation.
5. The uv rollback note is stated for receipts without constraints (D4); the proof-bound and
   coordinate gates look only at upgrade actions; the CLI's `--catalog` and `--json` survive the
   `up` and `rb` subcommands; two CLI tests that sat after the `__main__` guard now run.

Findings not fixed, with their reason:

- A young target that names an advisory passes the age gate (D6, from the approved design).
  Recorded here as a risk: if advisories should block instead, that is a new decision.
- A uv tool installed with a version spec in its requirement is planned as if it were unpinned,
  and the catalog follow-up does not name it. The tools on this host use plain requirements;
  a spec-pinned tool needs a decision on how the catalog records the spec.
- A receipt id to the second can collide for two applies in the same second; apply also cannot
  tell a changed line ending from a changed file in an unchanged check. Neither arises at the
  one-person, one-apply-at-a-time load of this host.

## Closeout (2026-12-23)

- mise had no newer release for four days after the uv and npm rehearsals. On 2026-12-23 the owner
  approved staging the candidate: the global `architecture-publisher` was set to 0.29.0, the release
  before the current one, and `plan` and `apply` then upgraded it to 0.30.0 and rolled it back. The
  global `config.toml` after the rollback was byte-identical to the one saved before the upgrade, and
  after the return to `latest` it was byte-identical to the one before the rehearsal. Receipts
  `20261223T103428Z-e90e7e15` and `20261223T103440Z-dd65948d`. Both versions are real releases; only
  the moment of the candidate was arranged.
- Changes of phase 3 landed before this one was archived, so two requirements here were brought up to
  date: the channels a plan covers, and the catalog follow-up, which uv has as well.
