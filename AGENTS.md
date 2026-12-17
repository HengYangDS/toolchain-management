# toolchain-management

- Read `README.md` first.
- This repository owns host toolchain management: `tools.toml`, the generated `Brewfile` and `Brewfile.uv`, `libexec/tools-manifest.py`, `libexec/supply-census.py` and their tests, `inventory.md`, `upgrade-runbook.md`, `supply-chain.md`, research, decisions and plans. It does not install or change host software; each channel keeps its execution owner. This repository is maintained by the Claude Code 软件供应链 session, which also owns host Homebrew (D-50).
- Migrated from `~/projects/agentic-workstation-notes` on 2026-12-17 (source commit `586d304`); that repository keeps only a pointer. The host link `~/.local/libexec/agent/supply-census.py` points here.
- Run `just check` before committing (prettier, unit tests, `generate --check`). After editing `tools.toml`, run `python3.14 -I libexec/tools-manifest.py generate`.
- Follow the global rules in `~/.claude/CLAUDE.md` and `~/projects/agentic-workstation-notes/rules/AGENTS.md`.
- `explainer/` holds the one-page HTML and its source draft; render with the `answer-me-with-html` skill's `am` CLI. `docs/committee/` holds archived originals and is not formatted.
