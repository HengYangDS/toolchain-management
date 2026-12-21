---
subject: toolchain-management:decision:pnpm-service-backup
role: decision
state: canonical
decision_id: DR-0007
decision_status: accepted
date: 2026-12-21
relations:
  current_owner: ../architecture/product.md
  constrained_by: dr-0003-governed-product.md
  updates: dr-0004-plan-and-apply.md
---

# DR-0007: pnpm Globals and the Service They Run

Purpose: preserve how phase 3 puts pnpm globals and the service one of them runs (Paperclip)
under the plan-and-apply contract, what the catalog declares for that service, and what the
rollback names.

## Context

DR-0004 and DR-0005 left pnpm for a later Change of phase 3. The upgrade guide's step 5 gave the
Paperclip procedure by hand: back up its database, install the new version with pnpm in an owned
folder, restart its LaunchAgent, and read its health endpoint for the new version. Paperclip is
one of the pnpm globals that the pnpm global listing reports at the pnpm global root
`~/Library/pnpm/global/v11`, installed from the npm registry, and run by the LaunchAgent
`ing.paperclip.paperclipai` with the command
~/Library/pnpm/paperclipai run --instance default.

pnpm's backup command prints banner lines, then one JSON object, then a closing line, so the
backup file path is read from the last JSON object in its output. Homebrew's pnpm formula was
updated after the guide step was written; the pnpm global layout is not part of the catalog.

## Decision

- A pnpm entry in the catalog may declare a `service` table: its LaunchAgent `label`, the
  `health` URL, the JSON field of that URL that holds the running version (`version_field`), and
  a `backup` table with the argv list `command` to back up its data and the JSON key
  (`file_field`) of the backup file that the command prints. The catalog rejects unknown keys in
  either table, a health URL that is not http or https, and a command that is not a list of
  one-line strings. pnpm entries take no `hold` field, as the host-catalog spec fixes.
- The plan targets the registry's `latest` dist-tag of the named global (the pnpm global listing
  reads the installed version); a version published less than the release age ago carries the same
  advisory note as an npm global. The plan observes the installed globals, pnpm's global bin
  folder and whether each declared LaunchAgent is enabled (read from the launchctl disabled
  list; a label absent from it is enabled).
- One action per outdated declared global. Its commands run in order: the declared backup
  command when the entry has a backup; the pnpm install into the toolchain work folder; and,
  when the service's LaunchAgent is enabled, the launchctl kickstart of its label. A disabled
  LaunchAgent gets no restart and no health read, and the plan says so. The action's verify
  reads the installed version from pnpm and, when the service restarts, reads the health URL
  until its version field equals the target. A health read that fails is retried once a second
  for up to 30 seconds because the service is still starting; a health that answers with
  another version fails at once.
- A failed backup stops the action before the install and the restart: apply stops an action at
  its first non-zero exit, and the backup is the first command.
- The rollback action reinstalls the receipt's previous version with pnpm, restarts the
  LaunchAgent when it is enabled, and verifies the installed version and the health version the
  same way. It names the backup file the upgrade run printed, read from the receipt, and says
  that restoring it by hand discards data written since the backup. The tool does not restore
  the database itself.
- The in-use paths of a pnpm action are the package folder pnpm reports for the global and the
  shim in the pnpm global bin folder; the other gates judge upgrades only, as for the other
  channels.

## Alternatives Rejected

- Restoring the database backup automatically on rollback: restoring discards every write since
  the backup, so it stays a decision the owner takes by hand.
- Reading health before the restart or polling for the service's process: the LaunchAgent label
  is the service's identity and the health URL its own report of the running version; a process
  name can match an old or a duplicate process under pnpm's hashed package folders.
- A pnpm census channel: pnpm globals take the same registry age as npm, and the plan reads the
  registry directly; a census row for pnpm was not needed by this Change.

## Consequences and Boundary

- A pnpm plan needs the registry and the host's pnpm; the tests use fake runners and fabricated
  registry documents.
- A service restart is a launchctl kickstart; a service whose LaunchAgent is disabled is
  upgraded without a restart, and its health is not verified.
- A rollback does not restore Paperclip's database; the plan names the backup file and leaves
  the restore to the owner.
- A real pnpm upgrade and rollback through the tool stay unverified until a stable Paperclip
  release newer than the installed one exists.
- Go and taps, mas and the guide rewrite stay for later Changes of phase 3.

## Evidence and Revisit

Decided by the repository's owner on 2026-12-21 with the approval of the phase 3 design; the
OpenSpec Change `pnpm-service-backup` carries it. Revisit when a second pnpm global declares a
service, or when a service needs a restart that is not a LaunchAgent kickstart.
