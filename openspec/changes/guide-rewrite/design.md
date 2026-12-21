## Context

See proposal.md - Why. The product's commands were added by the Changes `plan-apply-rollback`
(uv, npm, mise), `homebrew-plan-apply`, `homebrew-rollback`, `pnpm-service-backup`,
`go-and-taps` and `mas-upgrade`. The guide's prose and tables were edited step by step as each
landed, which kept them correct but not even.

## Goals / Non-Goals

- Goals: one consistent description of what `toolchain plan`, `apply` and `plan rollback` do
  for each channel the product covers, beside the native commands the plan runs; the guide's
  knowledge kept whole.
- Non-Goals: changing the product, the catalog or any other document; rewriting the "Steps
  that have bitten" entries, which stay as recorded history; moving the notes repository's
  stale `upgrade-runbook.md` mention (it goes to the notes session).

## Decisions

- Each step in "4. Order" states the product command first and the native command the plan
  runs, so a reader sees both what to type and what it does. Steps that are not upgrades (the
  taps note, Command Line Tools) stay manual and say why.
- The age table gains a Go tools row (the module proxy's publish time; the plan's age gate
  holds a young release) and an App Store row (no publish time; mas actions are exempt and the
  plan notes it). The pnpm and Homebrew rows name the plan's age gate as the check.
- The rollback table's uv tools, npm globals and mise global tools rows name `toolchain plan
rollback <receipt>` first and keep the by-hand command after it; a new App Store row says no
  rollback is offered. The Go, pnpm and Homebrew rows already name the product.
- "Not verified" adds Go tools and App Store apps as tested only with fake runners.
- "Who upgrades" names 工具链管理 as the session that owns Homebrew now, with the owner's
  2026-11-26 word naming it 软件供应链 kept as quoted history.

## Risks / Trade-offs

- The guide is the acceptance document a reader follows before a pass; a wrong command here
  costs a pass. The commands come from the product's README and its Change specs, not from
  memory.
- The guide stays one page; long explanations of the engine stay in the product architecture.

## Migration Plan

Rewrite `docs/guides/upgrade.md`, run `mise run check` (Prettier and the markdown checks), land.
