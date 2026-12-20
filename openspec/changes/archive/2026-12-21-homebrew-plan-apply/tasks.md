## 1. Catalog and policy schema

- [x] 1.1 Extend `catalog` with the claim fields: `apps` and `paths` on cask entries and on
      `[[unmanaged]]` entries, validated as non-empty lists of absolute paths (`apps` under
      `/Applications` and ending in `.app`); done when the catalog suite accepts each field on
      its allowed carrier and refuses it elsewhere and malformed.
- [x] 1.2 Declare this host's first discovery run in `catalog/tools.toml` (the installed casks
      `android-studio`, `craft-anything`, `multipass`; `apps` and `paths` on the casks whose
      artifacts do not name every bundle or path) and in `catalog/policy.toml` (`apps` and
      `paths` on `[[unmanaged]]` entries, including the Claude Code rm-guard; the JetBrains
      Toolbox scripts are `paths` on the `jetbrains-toolbox` cask entry); done when the host
      catalog loads and `toolchain status` reports nothing unclaimed.

## 2. Channel helpers

- [x] 2.1 Add Homebrew's outdated list, installed version read-back, cellar, cask info and
      bundles, publish time and upgrade command to `channels/homebrew`; done when their tests
      pass against fake runners.

## 3. Gates

- [x] 3.1 Add the Homebrew action environment, the `lsof -nP -d txt` keg probe merged into
      `in-use`, and the automatic `app-running` gate; done when the gate suite covers a keg
      process found by `pgrep`, one found by `lsof`, a running cask app refused and a clean cask
      passing.
- [x] 3.2 Add `plan_homebrew` building formula and cask upgrade actions (targets, whole-channel
      default, pinned refusal and skip, undeclared refusal, bundles, keg, no-rollback note) and
      wire them into `plan` and `plan rollback`; done when the plan suite covers each path and a
      rollback of a Homebrew receipt is refused with exit 2.
- [x] 3.3 Add formula and cask verification to `apply`; done when the apply suite covers a
      verified Homebrew upgrade and a cask whose bundle is missing (`verify_failed`).

## 4. Ownership discovery

- [x] 4.1 Build `ownership`: claim collection from declared casks (artifacts plus `apps` and
      `paths`), App Store receipts and `[[unmanaged]]` entries, channel prefix reads, PATH scan
      with symlink resolution and owner candidate, and the unread-source error; done when its
      suite covers each claim kind, a symlinked executable, an unread source and the report.
- [x] 4.2 Wire discovery into `status` and the CLI exit code; done when the CLI suite covers an
      unclaimed app exiting 1 and a fully claimed host exiting 0.

## 5. Documentation

- [x] 5.1 Update `docs/architecture/product.md`, `docs/guides/upgrade.md`, `README.md`,
      `AGENTS.md` and `CHANGELOG.md` for the Homebrew channels and discovery; done when
      Prettier's check passes.
- [x] 5.2 Write `docs/decisions/dr-0005-homebrew-plan-apply.md` for the decisions above; done
      when `docs/decisions/README.md` lists it.

## 6. Verification

- [x] 6.1 Run `mise run check`; done when the suite, coverage, OpenSpec validation and Prettier
      pass.
- [x] 6.2 Have a reviewer who has not seen the Change review the whole diff; done when each
      finding is answered in code or in this design.

## 7. Host rehearsal

- [x] 7.1 Run one real Homebrew batch through `toolchain plan upgrade` and `toolchain apply`
      after the owner's yes; done when the receipt records the actions as `ok` and the installed
      versions read back match the plan.
- [x] 7.2 Rehearse one formula rollback on this host after 7.1 and record the native command in
      the guide's rollback section; done when the previous version is installed again and the
      command is written down, so a later Change can offer Homebrew rollback.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
- Reinstall the installed `toolchain` uv tool from the accepted checkout.
