## Context

The 2026-12-26 batch (`6a659774`) moved the uv tool `openevolve` to 0.4.2. The catalog is the
host's record of the installed and intended versions: `spec` names the installed version.

## Goals / Non-Goals

- Goal: bring the uv entry back in line with the installed tool.
- Non-goal: changing the planner, the apply gates or the release age.

## Decisions

- Follow the same shape as `catalog-uv-1224` (2026-12-24): set `spec` to the installed version
  exactly as the apply receipt's `catalog_followup` reported it (`==0.4.2`, no extras).
- Before this Change the apply failed once with `No interpreter found at path
/opt/homebrew/Cellar/python@3.14/3.14.10/...`; the tool's uv receipt was repaired in place at
  the same version 0.4.1 with the current python before the plan succeeded. That repair is
  recorded in `~/projects/handoffs/2026-12-26-host-upgrade/README.md`.

## Risks / Trade-offs

- Pinning the exact version means a later upgrade needs another follow-up Change, as before. This
  is the catalog's existing convention for uv tools.
