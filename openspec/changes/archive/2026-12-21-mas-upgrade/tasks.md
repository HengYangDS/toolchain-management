## 1. mas channel

- [x] 1.1 Add mas's JSON record parsing, installed and outdated lookups, the Spotlight state
      and the upgrade command helpers; done when the channel tests cover each.
- [x] 1.2 Keep reconcile reading the mas list as before; done when the existing channel test
      still passes.

## 2. Plan, apply and rollback

- [x] 2.1 Plan mas upgrades: one action per outdated declared app, app bundle and no-rollback
      note, Spotlight off refused; done when the plan tests cover an outdated app, an
      up-to-date app, an undeclared target, a missing app and Spotlight off.
- [x] 2.2 Verify a mas action from the app list and refuse a rollback for a mas receipt; done
      when the apply tests cover a match, a wrong version and the rollback refusal.
- [x] 2.3 A failed mas action's report says no rollback is offered; done when the apply test
      covers it.

## 3. Documentation

- [x] 3.1 Write `docs/decisions/dr-0009-mas-upgrade.md` and list it in
      `docs/decisions/README.md`; done when Prettier's check passes.
- [x] 3.2 Update `README.md`, `docs/architecture/product.md`, `docs/guides/upgrade.md`,
      `AGENTS.md` and `CHANGELOG.md`; done when the check passes.

## 4. Verification

- [x] 4.1 Run `mise run check`; done when the suite, coverage, OpenSpec validation and Prettier
      pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
- Reinstall the installed `toolchain` uv tool from the accepted checkout.
