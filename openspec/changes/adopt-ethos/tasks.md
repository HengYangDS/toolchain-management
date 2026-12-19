## 1. Paradigm carriers

- [ ] 1.1 Apply ETHOS's mechanical repairs (`.gitattributes`, `.editorconfig`, the OpenSpec rules,
      `CHANGELOG.md`) with `ethos lane repair-paradigm --apply`; done when `ethos status` reports
      none of those gaps.
- [ ] 1.2 Add `pyproject.toml` (`requires-python = ">=3.14,<3.15"`, no runtime dependencies, dev
      group pytest, pytest-cov, pytest-reportlog, script `toolchain`), `uv.lock`, `VERSION`
      `0.1.0` and `.config/checks/{ruff,pytest,coverage}/`; done when `uv lock --check` passes.
- [ ] 1.3 Pin Python, uv, Ruff, Node and Prettier beside ETHOS in `.config/mise/config.toml` with
      `locked = true` and the tasks `bootstrap`, `check` and `fix`, and remove `justfile`,
      `.prettierrc` and `.prettierignore`; done when `mise run check` runs and `ethos status`
      reports no `toolchain_*` gap.
- [ ] 1.4 Declare the static and behavior gates in `.ethos/profile.toml` and the GitHub peer in
      `.ethos/release.toml`, and rename the remote `origin` to `github`; done when `ethos status`
      reports no gate or peer gap.

## 2. Catalog

- [ ] 2.1 Move `tools.toml` to `catalog/tools.toml` and the wheels to `catalog/vendor/` (marked
      `linguist-vendored`), add the runbook's hold reasons as `hold` and the command's own uv
      entry, and write `catalog/policy.toml` (age source, actors, unmanaged sources); done when
      the catalog loads in the suite's real-catalog test.
- [ ] 2.2 Build `catalog` (discovery, validation of both files, reference resolution) with its
      tests, including a missing wheel, a `hold` outside the census channels, an unknown policy
      key and a missing configuration; done when those tests pass.

## 3. Engine

- [ ] 3.1 Build `process` and `requirements` with their tests; done when the suite covers both.
- [ ] 3.2 Build `channels/` and `reconcile` from `tools-manifest.py`'s readers, with the npm
      runtime and the npm executable derived as the design says, and port their tests; done when
      the suite passes.
- [ ] 3.3 Build `census` and the census readers of `homebrew`, `uv` and `npm` without the Skills
      channel, with the actor rule for `brew update` and catalog holds, and port their tests;
      done when the suite passes.
- [ ] 3.4 Build `brewfile` (export with absolute wheel URLs) with its tests; done when the
      exported Brewfile equals the tracked one apart from its comments, and the uv file differs
      only in its comments, its file URLs and the command's own entry.
- [ ] 3.5 Build `cli` (`status`, `reconcile`, `census`, `export`, `--json`, exit codes 0, 1 and 2)
      with its tests, and remove `libexec/`; done when `toolchain --help` lists the four verbs.
- [ ] 3.6 Run the old `tools-manifest.py reconcile --json` and the new
      `toolchain reconcile --json` on the same host state; done when every channel's declared,
      installed, missing, undeclared and mismatch values are equal apart from the uv wheel path
      the move changes and the command's own entry, which is installed after landing.

## 4. Documentation

- [ ] 4.1 Move `supply-chain.md`, `inventory.md`, `docs/committee/`, the 12-17 research and plan
      and `explainer/` verbatim to `~/projects/handoffs/toolchain-management-history/`, and write
      `docs/decisions/` with DR-0001 to DR-0003 and its README; done when `ethos status` reports
      no front-matter, authored-name or decision-record gap.
- [ ] 4.2 Write `docs/architecture/product.md` from the approved product design, without
      conversation detail; done when it names every phase and the extension points.
- [ ] 4.3 Rewrite `upgrade-runbook.md` as `docs/guides/upgrade.md` with the new commands, and
      write `README.md`, `AGENTS.md` (opening with ETHOS's entry), `CONTRIBUTING.md` and
      `docs/README.md`; done when Prettier's check passes and every relative link resolves.

## 5. Verification

- [ ] 5.1 Run `mise run check` and `ethos prove --readiness`; done when both pass and
      `ethos status` reports no required gap.
- [ ] 5.2 Have a reviewer who has not seen the Change review the whole diff; done when each
      finding is answered in code or in this design.

## Workflow follow-up

- Full proof under a host ticket, archive, land on `dev`, publish to GitHub.
- The design's Migration Plan: install the command, reinstall `agent-reach`, move the audit's
  step 10, remove the census link, hand the README pointer to the notes session.
- Measure the catalog-only Change cost named in the product design's risks.
