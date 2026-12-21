## Context

See `proposal.md` for why. DR-0004 deferred pnpm to phase 3; the upgrade guide's step 5 and
its rollback table already name the native commands for Paperclip on this host:
`~/Library/pnpm/paperclipai db:backup -c ~/.paperclip/instances/default/config.json
--filename-prefix paperclip-pre-upgrade`, then `pnpm add -g paperclipai@<version>` in an owned
folder, then `launchctl kickstart -k gui/$(id -u)/ing.paperclip.paperclipai` and a read of
`/api/health` on port 3100 for the new version. `pnpm view paperclipai time` is the source for
stable versions: nightly, canary and beta tags are not. The host's pnpm is the Homebrew formula
`pnpm` 12.30.1; its globals live under `~/Library/pnpm/global/v11` with shims in
`~/Library/pnpm`.

## Goals / Non-Goals

**Goals:**

- Plan, apply and roll back a declared pnpm global, with the service's database backed up
  before the version changes and the service restarted and read back after.
- Keep the host's Paperclip paths, LaunchAgent label, health URL and backup command in the
  catalog, not in the engine.

**Non-Goals:**

- Restoring a Paperclip database backup automatically: it discards data written since the
  backup, so the rollback plan names the file and leaves the restore to the owner.
- A pnpm census channel; the plan reads the registry's `latest` tag directly.
- Go and taps, mas and the guide rewrite, which stay for later Changes of phase 3.

## Decisions

### D1. The stable target is the registry's `latest` dist-tag

pnpm globals come from the npm registry. The plan reads the package document the npm channel
already reads for publish times and takes `dist-tags.latest` as the target and `time[target]`
as its publish time, so a nightly, canary or beta tag that is newer than `latest` is never a
target. The installed versions come from `pnpm ls -g --depth=0 --json`, the read `reconcile`
already uses. Advisories are queried in the npm ecosystem. pnpm's own outdated output is not
parsed: its shape is not needed for the two facts the plan takes from the registry.

### D2. The catalog declares the service and its backup

A pnpm entry may carry `service`: `label` (the LaunchAgent label), `health` (the health URL),
`version_field` (the JSON field of the health response holding the running version), and an
optional `backup` with `command` (an argv list; its `~/` references resolve against the home
directory at plan time) and `file_field` (the JSON field of the backup command's output that
names the backup file). The engine knows pnpm and launchd; the Paperclip subcommand, its
config path and prefix, the label and the health URL are this host's facts and live in
`catalog/tools.toml`.

### D3. Commands run in the order backup, install, restart

For an entry with a service the action's commands are: the declared backup command, when the
entry declares one; the install, `pnpm --dir <work> add -g <name>@<version>`, with the plan's
work folder as the owned folder pnpm runs in; and, when the LaunchAgent is enabled according
to `launchctl print-disabled gui/<uid>`, `launchctl kickstart -k gui/<uid>/<label>`. Apply
already stops an action at the first non-zero exit, so a failed backup stops before the
install. The plan observes the enabled state into its observations, so a change to it makes
apply's re-plan stale. When the LaunchAgent is disabled the plan omits the restart and the
health read and notes it.

### D4. Verify reads the installed version and the health version

Apply verifies the installed version from pnpm's global list and, when the action names a
health URL, reads it and compares `version_field` with the target. `launchctl kickstart -k`
returns while the new service is still starting, so a health read that fails (connection
refused or a read error) is retried every second for at most 30 seconds; a response that
answers with another version fails at once, because waiting does not change a running
version.

### D5. Rollback reinstalls the previous version and names the backup

A pnpm rollback action reinstalls the receipt's `from` version from the rollback plan's work
folder, restarts the service when its LaunchAgent is enabled at rollback plan time, and
verifies the installed version and the health version. The rollback plan reads the upgrade's
backup run from the receipt and takes the file named by the backup's `file_field` from its
last JSON object; the note names that file and says that restoring it stays manual, because
it discards data written since the backup. When the receipt records no backup file the note
says so and still plans the reinstall.

### D6. Gates and in-use paths stay as for every other channel

The pnpm action's in-use paths are the package folder pnpm reports and the global shim
`<pnpm bin -g>/<name>`. The in-use gate probes them like any other action's paths; the plan
notes that the running service may show in the gate. The `hold`, `age`, `proof-bound` and
`coordinate` gates judge a pnpm action by its key as they judge any other action. The pnpm
entry gains no `hold` field: the host-catalog spec allows `hold` only on the channels the
census reads.

## Risks / Trade-offs

- `pnpm --dir <work> add -g` is run from the plan's work folder; pnpm resolves the global
  folder from its own configuration, not from that folder.
- The backup command prunes backups older than the retention Paperclip's config sets (30 days
  by default); the new backup is written before the install starts.
- The in-use gate matches processes by command line; pnpm's global folder is reached through
  a symlink whose name may differ in a running process's command line, so the running service
  may not be listed. The action restarts the service anyway.
- The health wait adds up to 30 seconds to an apply whose restarted service never answers;
  the action is then recorded `verify_failed`.

## Migration Plan

Land through ETHOS, publish to GitHub and reinstall the installed `toolchain` uv tool from the
accepted checkout. A real pnpm upgrade and its rollback through `toolchain plan` and `apply`
stay unverified on this host until a new stable Paperclip release passes the release age; the
guide's Not verified list says so.
