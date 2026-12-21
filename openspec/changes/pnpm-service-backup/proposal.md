## Why

Phase 3 of the product gives the remaining channels plan, apply and rollback, and names pnpm
with its service's backup (DR-0004, DR-0005, DR-0006). The pnpm channel is read-only today: it
reconciles declared globals and nothing plans, applies or rolls back one. On this host the
declared pnpm global is Paperclip, a LaunchAgent whose database must be backed up before its
version changes and whose service must be restarted and read back after.

## What Changes

- The pnpm channel gains its reads and commands: the installed globals and their folders from
  pnpm's global list, the global bin folder, the stable target from the registry's `latest`
  dist-tag and its publish time, the install command run from an owned work folder, the
  LaunchAgent enabled state and restart command, and the backup file a backup command reported.
- `toolchain plan upgrade` accepts `pnpm:<name>` and plans every outdated declared pnpm global.
  A pnpm entry may declare its `service` in the catalog: the LaunchAgent label, the health URL
  and version field, and an optional backup command with the JSON field naming its file.
- A pnpm upgrade action runs the declared backup command, then installs the target version,
  then restarts the LaunchAgent when it is enabled; apply verifies the installed version and
  the health response's version, retrying the health read only while it cannot be read.
- `toolchain plan rollback` reinstalls the previous version, restarts the service and verifies
  both; it names the database backup file the upgrade's backup reported and notes that
  restoring it stays manual.
- `docs/decisions/dr-0007-pnpm-service-backup.md`, `README.md`, `docs/architecture/product.md`,
  `docs/guides/upgrade.md`, `AGENTS.md` and `CHANGELOG.md` describe the pnpm channel and the
  service contract.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `host-catalog`: a pnpm entry accepts a `service` table with its label, health URL, version
  field and optional backup command and file field.
- `plan-and-apply`: pnpm plans, the backup-install-restart command order, the health verify and
  the pnpm rollback.

## Impact

- Host software: this Change changes no host software; an upgrade or rollback runs only through
  `toolchain apply` after the owner's yes.
- Catalog: `catalog/tools.toml` declares the service and backup of `paperclipai`. The catalog
  schema gains the `service` field on pnpm entries.
- Plans and receipts: new `pnpm` actions; existing uv, npm, mise and Homebrew plans and
  receipts are unchanged.
- No new dependency; the package stays standard-library only.
