## Context

`apply` plans the request again and refuses when the digest differs, so the owner's yes stays bound
to what was shown. The digest also covered facts no action rests on: every installed npm, pnpm and
App Store version, and every outdated formula, cask and app. uv plans never recorded such facts.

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
- Keep the names of outdated formulae for a formula action. Homebrew upgrades outdated dependents and
  dependencies with the named formula unless `HOMEBREW_NO_INSTALLED_DEPENDENTS_CHECK` is set, and
  setting it risks broken linkage. The plan does not list those moves yet; a later Change can put
  them in the action's closure.
- Leave rollback plans and the saved mise `config.toml` as they are: a rollback has one observation
  for all its npm or pnpm items, and the mise rollback needs the whole file.
- Ask GitHub for the newest commit to the file as of `tap_git_head`, the tap commit Homebrew's
  metadata names. Read on 2026-12-23 at an older tap commit, it gave opencodex 2.100.31 and
  skills-manager 1.47.0 while the tap already held 2.100.34 and 1.48.0. Matching the version in
  commit messages was rejected: a rebuild or a checksum fix does not name the version.
- Keep the reason a tool is held in the plan file but outside the digest. Otherwise a release of a
  tool the plan does not move would make the plan stale again.
- When a named package cannot move without moving a held tool, the plan fails and names the hold. This
  is always so when the installed tool is younger than the release age, since the compile uses the
  same window and cannot select it.

## Risks / Trade-offs

- Someone who upgrades an unrelated package between plan and apply no longer stops the apply. The
  gates still read the processes, memory and holds at apply time.
- When Homebrew's metadata names no tap commit, the newest commit is used, as before.
- A uv tool whose installed release was withdrawn from PyPI stays held, now with its reason. A
  yanked installed version can still be planned back to an older one when the only newer release is
  inside the window; the planner has no version order to refuse it with.
- When the installed upload time is unread, an action that moves only a named package still needs the
  age acknowledgement at apply, because the gate judges the tool's own time.

## Review

One reviewer who had not seen the Change read commit `7cd634f` on 2026-12-23 and reported nine
findings. Two would have let a confirmed plan change unseen: outdated formulae that `brew upgrade`
moves with the named one, and the second npm or pnpm item of a rollback. The first is back in the
digest and the rollback planner is unchanged by this Change. The others corrected hold reasons that
could be false or missing, and statements in these documents. All nine are answered here.
