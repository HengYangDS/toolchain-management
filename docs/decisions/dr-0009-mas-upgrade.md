---
subject: toolchain-management:decision:mas-upgrade
role: decision
state: canonical
decision_id: DR-0009
decision_status: accepted
date: 2026-12-21
relations:
  current_owner: ../architecture/product.md
  constrained_by: dr-0003-governed-product.md
  updates: dr-0004-plan-and-apply.md
---

# DR-0009: App Store Apps in Plan and Apply, With No Rollback

Purpose: preserve how phase 3 brings Mac App Store apps under plan and apply, what the
planner reads from mas, why a mas action is exempt from the release age, and why no rollback
is offered.

## Context

DR-0004 left mas for a later Change of phase 3. The phase 3 design (D6) makes mas one thin
channel: update an outdated app only while it is not running, refuse while Spotlight indexing
is off because the mas lists are empty then, and offer no rollback because the App Store
keeps one version. The guide's retry once on a TLS error is the owner's judgement, not an
automatic retry in apply.

Read on this host on 2026-12-21: mas is 7.0.0 from the Homebrew formula; the mas list and
the outdated list each print JSON with one object per line, naming the app id, the installed
version, the path under the data volume's Applications folder and, for an outdated app, the
new version (21 apps installed, 2 outdated: Taska 2.5 to 2.5.1 and WPS Office 12.1.30313 to
12.1.30324); Spotlight indexing is enabled; the update subcommand is also spelled upgrade and
takes the app id.

## Decision

- The planner reads the installed apps and their versions from mas's JSON list and the
  pending updates and their new versions from mas's JSON outdated list. Each line is one
  object. A declared app that is absent from the installed list is refused; an installed app
  that is not in the outdated list has no action.
- Before planning any App Store app the planner reads the Spotlight state from mdutil. A
  reading of indexing disabled, or one that names neither state, refuses the plan.
- One action per outdated declared app: its command is the mas upgrade of the app id, from
  the installed version to the new version the outdated list names. Its running-app check is
  the app bundle path mas reports, with the data volume's firmlink prefix removed so it
  matches the path a running process shows. Verify reads the version from the `Info.plist` of
  the bundle at that path and compares it with the new version; a mismatch or an unreadable
  bundle records a failed verification. A plan is refused when mas names no path for the app.
- The App Store names no publish time and has no OSV ecosystem, so the release age cannot
  judge a mas action; the action is marked exempt, with a note that the release age does not
  apply.
- No rollback is offered: the plan notes that the App Store keeps no previous version, a
  rollback request for a receipt holding an App Store action is refused, and a failed
  action's report says no rollback is offered instead of naming a rollback plan.
- Apply stops at the first non-zero exit as for every channel; a TLS error is retried only by
  the owner planning again.

## Alternatives Rejected

- Reading the installed version back from the mas list, which this record first chose: on
  2026-12-23 the first real upgrade (WPS Office 12.1.30313 to 12.1.30324) completed, but the list
  gave no version for the app, which stopped the batch before its last 14 actions. mas finds apps
  through Spotlight, so the likely cause is that the replaced bundle was not indexed yet.
- Waiting for the mas list to name the app again: how long indexing takes is unknown, and the
  bundle the upgrade replaced already answers.
- Treating a missing Spotlight state as enabled: the mas lists would be silently empty and a
  plan would say nothing is outdated.
- An automatic retry on a TLS error: the design keeps that judgement with the owner, and
  apply stops on the first failure for every channel.
- A rollback by reinstalling an older version: the App Store serves only the current version.

## Consequences and Boundary

- The tests use fake runners, fabricated mas lists and fabricated app bundles.
- The mas update of 2026-12-23 ran without a controlling terminal, so it could not ask for a
  password there, and completed. Whether macOS showed a dialog was not observed; the command's
  help says it requires root privileges.
- An App Store app whose upgrade leaves the bundle's version unchanged fails verification.
- The guide rewrite stays for the last Change of phase 3.

## Evidence and Revisit

Decided by the repository's owner on 2026-12-21 with the approval of the phase 3 design; the
OpenSpec Change `mas-upgrade` carries it. The Change `mas-verify-bundle` moved verify to the
bundle on 2026-12-23, when all 21 installed apps read the same version in the mas list and in
their bundles. Revisit when the mas command gains a noninteractive way to upgrade without
administrator rights, or when the App Store exposes publish times.
