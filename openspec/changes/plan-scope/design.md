## Context

`apply` plans the request again and refuses when the digest differs, so the owner's yes stays bound
to what was shown. The digest also covered facts no action rests on: every installed npm, pnpm and
App Store version, and every outdated formula, cask and app. uv and mise never recorded such facts.

## Goals / Non-Goals

- Goal: a confirmed plan stays valid until something it moves changes.
- Goal: the publish time and age shown are those of the version the plan installs.
- Goal: a uv plan never reinstalls a tool for nothing, and says why a tool is held.
- Non-goal: any change to the gates, to what the owner confirms, or to the release age itself.

## Decisions

- Drop the unrelated facts instead of filtering them. Each action already records its installed
  version, target, publish time, commands, paths and bundles, and all of them are in the digest. A
  request without a target still goes stale when another declared item becomes outdated, because
  that adds an action.
- Ask GitHub for the newest commit to the file as of `tap_git_head`, the tap commit Homebrew's
  metadata names. Read on 2026-12-23 at an older tap commit, it gave opencodex 2.100.31 and
  skills-manager 1.47.0 while the tap already held 2.100.34 and 1.48.0. Matching the version in
  commit messages was rejected: a rebuild or a checksum fix does not name the version.
- Keep the reason a tool is held in the plan file but outside the digest. Otherwise a release of a
  tool the plan does not move would make the plan stale again.
- When a named package cannot move without moving a held tool, the plan fails and says so.

## Risks / Trade-offs

- Someone who upgrades an unrelated package between plan and apply no longer stops the apply. The
  gates still read the processes, memory and holds at apply time.
- When Homebrew's metadata names no tap commit, the newest commit is used, as before.
- A uv tool whose installed release was withdrawn from PyPI stays held, now with its reason. A
  yanked installed version can still be planned back to an older one when the only newer release is
  inside the window; the planner has no version order to refuse it with.
