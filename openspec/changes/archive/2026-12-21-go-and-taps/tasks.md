## 1. Go channel

- [x] 1.1 Add Go's bin folder, binary path, build-info version, proxy escaping and latest
      version, and install command helpers; done when the channel tests cover each.
- [x] 1.2 Add the Go ecosystem to the advisory query; done when a test shows a Go advisory is
      queried with the module path and ecosystem.

## 2. Plan, apply and rollback

- [x] 2.1 Plan Go upgrades from the module proxy's latest: one action per outdated declared
      tool, publish time, advisories, in-use path and verify; done when the plan tests cover an
      outdated tool, an up-to-date tool, an undeclared target, an uninstalled tool and a tap
      target refused.
- [x] 2.2 Verify a Go action from the installed binary; done when the apply tests cover a match
      and a wrong version.
- [x] 2.3 Plan and verify a Go rollback reinstalling the previous version; done when the
      rollback test covers it.

## 3. Documentation

- [x] 3.1 Write `docs/decisions/dr-0008-go-tools-and-taps.md` and list it in
      `docs/decisions/README.md`; done when Prettier's check passes.
- [x] 3.2 Update `README.md`, `docs/architecture/product.md`, `docs/guides/upgrade.md`,
      `AGENTS.md` and `CHANGELOG.md`; done when the check passes.

## 4. Verification

- [x] 4.1 Run `mise run check`; done when the suite, coverage, OpenSpec validation and Prettier
      pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
- Reinstall the installed `toolchain` uv tool from the accepted checkout.
