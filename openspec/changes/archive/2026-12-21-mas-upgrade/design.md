# Design: mas-upgrade

## Context

The phase 3 design (D6) fixes mas as one thin channel: `mas upgrade <id>` only while the app
is not running; refuse when Spotlight indexing is off (`mdutil -s /` reads Indexing disabled),
because the mas list is empty then; no rollback, since the App Store keeps one version, and
the plan says so. The guide's "retry once on a TLS error" is the owner's judgement, not an
automatic retry in apply.

Read on this host on 2026-12-21: mas is 7.0.0 from the Homebrew formula at
`/opt/homebrew/bin/mas`; `mas list --json` and `mas outdated --json` print one JSON object per
line with `adamID`, `name`, `version`, `path` and, for an outdated app, `newVersion` (21
installed, 2 outdated: Taska 2.5 -> 2.5.1 and WPS Office 12.1.30313 -> 12.1.30324);
`mdutil -s /` reads `Indexing enabled.`; `mas upgrade` is an alias of `mas update`, whose
usage is `mas update [options] [<app-id> ...]`.

## Goals / Non-Goals

- Goals: `toolchain plan upgrade mas:<name>`, apply verify and the running-app refusal for
  declared App Store apps, with the same contract as the other channels (digest-bound plan,
  gates, receipt, verify, stop on first failure).
- Non-Goals: a rollback; a release-age check (the App Store names no publish time); automatic
  retry on a TLS error; an install or uninstall verb; a Spotlight check before every mas
  command except the plan.

## Decisions

### D1. The app list and outdated list come from mas's JSON output

The planner reads `mas list --json` for the installed version and bundle path of each declared
id, and `mas outdated --json` for the pending updates and their `newVersion`. Each line is one
JSON object. An app that mas does not list as outdated has no action; a declared id that is not
installed is refused.

### D2. Spotlight off refuses the plan

Before planning any mas action the planner reads `mdutil -s /`; a reading of Indexing disabled
refuses the plan, because the mas lists rely on Spotlight and would be empty. Any other reading
that names neither state is refused too rather than assumed enabled.

### D3. One action per outdated declared app, refused while it runs

The action's command is `mas upgrade <id>`. Its `app_bundles` carries the bundle path mas
reported, so the existing automatic running-app gate refuses the batch while a process runs
from the bundle. Verify reads the installed version from `mas list --json` and compares it with
the new version; a mismatch records `verify_failed`.

### D4. No release age and no rollback

The App Store names no publish time and has no OSV ecosystem, so the age gate cannot judge a
mas action; the action is marked exempt with a note that the release age does not apply. The
plan notes that the App Store keeps no previous version, and `toolchain plan rollback` refuses
a receipt holding a mas action; a failed action's report says the same.

### D5. No automatic retry

Apply stops on the first non-zero exit as for every channel. A TLS error is retried only by
the owner running the plan again, as the guide says.

## Risks / Trade-offs

- `mas update` says it requires root privileges; whether it prompts for an administrator
  password or uses an existing App Store session is unverified until a real upgrade runs.
- An app that mas lists as outdated but whose new version stays the same after the upgrade
  fails verify; the receipt records the failure.
- Spotlight indexing off makes the mas lists empty; the plan refuses rather than plans nothing.

## Migration Plan

Land the Change, reinstall the `toolchain` uv tool from the checkout; no catalog change.
