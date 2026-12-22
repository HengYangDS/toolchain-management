# Working in this repository

Use the installed ETHOS product. Run `ethos status --json` in the target worktree and follow its current result; the version-matched guidance it reports under `governance_context.agent_guidance.path` is the operating contract. OpenSpec owns accepted Change intent and its task progress. Before changing tracked files, obtain a passing current `ethos lane prewrite` decision for the exact root and paths. This file grants no mutation authority, and no host state, projection or visible Work Lane does.

The shared writing and execution rules are in `~/projects/agent-rules/rules/AGENTS.md`
and the directory-family rules in `~/projects/AGENTS.md`. This file holds only this repository's
own rules.

## What goes where

- `catalog/` is this host: `tools.toml` declares the software of nine channels, `policy.toml` the
  source of the release age, the actors who may act and the owners of everything else, and
  `vendor/` the local wheels a uv entry installs. A host decision is written there with its
  reason, never in `src/`.
- `src/toolchain_management/` is the engine. It knows how each package manager works and nothing
  about this host; a host path is read from the tool at run time.
- `docs/` explains the product and keeps its decisions; dated host readings, run logs and session
  records stay in local evidence under `~/projects/handoffs/`, not here.

## Rules

- The host's Homebrew changes only through the session that owns the host supply chain; other
  sessions read. `plan` changes nothing; `apply` changes uv, npm, mise, pnpm global, Go tool, App Store app
  and Homebrew formula and cask software only for a plan whose digest the owner said yes to,
  after every gate passes (DR-0003, DR-0004, DR-0005, DR-0007, DR-0008, DR-0009).
- When the host and the catalog differ, the catalog changes through a Change of this repository
  and `toolchain reconcile` shows the difference until it lands.
- Tests use fake runners and invented fixtures; none calls the host's package managers or the
  network.
- Run `mise run check` before committing.
- Write a clock time only after running `date`; an event's time comes from `git log`, a file's
  mtime or a tool's reading, never from memory.
- A waiting or to-do item in a reply or record comes from the readings of the same turn
  (`mise outdated`, `toolchain census`, `brew outdated`, `git status`); never repeat an earlier
  list.
- A proof of an archived head and `ethos land --closeout` pass `--change <name>`, and
  `ethos publish` takes `ETHOS_CHANGE=<name>` in the environment; two valid proofs on one head
  with different commitments block with `stale_binding`.
