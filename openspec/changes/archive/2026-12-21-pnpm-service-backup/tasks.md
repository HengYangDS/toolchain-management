## 1. pnpm channel

- [x] 1.1 Add pnpm's global listing, bin folder, stable registry version, install, restart and
      backup-output helpers; done when the channel tests cover each and `reconcile` still reads
      the same installed names.
- [x] 1.2 Add the pnpm `service` field to the catalog schema with its validation, and declare
      `paperclipai`'s service and backup in `catalog/tools.toml`; done when the catalog tests
      accept a full service and refuse each malformed table.

## 2. Plan, apply and rollback

- [x] 2.1 Plan pnpm upgrades from the registry's latest tag: one action per outdated declared
      global, commands backup, install and restart, health verify, in-use paths and notes; done
      when the plan tests cover an upgrade with a service, a disabled LaunchAgent, a nightly
      newer than latest, an up-to-date global and an undeclared target.
- [x] 2.2 Verify a pnpm action: installed version and health version with a bounded retry on
      read failures; done when the apply tests cover a match, a wrong version and a read that
      fails before it answers.
- [x] 2.3 Plan and verify a pnpm rollback: reinstall the previous version, restart when
      enabled, name the backup file from the receipt or note none; done when the rollback tests
      cover both.

## 3. Documentation

- [x] 3.1 Write `docs/decisions/dr-0007-pnpm-service-backup.md` and list it in
      `docs/decisions/README.md`; done when Prettier's check passes.
- [x] 3.2 Update `README.md`, `docs/architecture/product.md`, `docs/guides/upgrade.md`,
      `AGENTS.md` and `CHANGELOG.md`; done when the check passes.

## 4. Verification

- [x] 4.1 Run `mise run check`; done when the suite, coverage, OpenSpec validation and Prettier
      pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
- Reinstall the installed `toolchain` uv tool from the accepted checkout.
