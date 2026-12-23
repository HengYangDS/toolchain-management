## 1. Catalog and policy schema

- [x] 1.1 Extend `catalog` with the plan fields (`owner_exempt`, `moves_with`, `follows`,
      `allow_scripts`), `Preflight`, `Check`, and their policy validation; done when the catalog
      suite accepts each new key and refuses each malformed table.
- [x] 1.2 Declare them for this host in `catalog/policy.toml` (`age.advisories`,
      `execution.state_dir`, `[preflight]`, `[[checks]]`) and `moves_with` on `hindsight-embed` in
      `catalog/tools.toml`; done when the host catalog loads with the new policy.

## 2. Channel helpers

- [x] 2.1 Add uv's installed and outdated reads, freeze, receipt option flags, replay, upgrade and
      compile commands, pin parsing and main requirement; done when their tests pass.
- [x] 2.2 Add npm's installed list, prefix, install command and tool paths; done when their tests
      pass.
- [x] 2.3 Add mise's rows, latest, use command, global config, excludes and publish time; done when
      their tests pass.

## 3. Gates

- [x] 3.1 Build `gates`: swap and pressure readings, admission tickets, the `pgrep -f` in-use
      probe, age judgement and the eight gates with acknowledgements; done when the gate suite
      covers every gate's pass and refusal paths.

## 4. Plan

- [x] 4.1 Build `plan`: request parsing, canonical digest, uv, npm and mise upgrade actions,
      rollback actions from a receipt, plan file read and write and the text report; done when the
      plan suite passes and a re-plan of the same request gives the same digest.
- [x] 4.2 Add advisory queries through OSV for uv and npm targets inside the age; done when a
      young target records its advisory ids and a failed query leaves a note.

## 5. Apply

- [x] 5.1 Build `apply`: digest check, re-plan staleness check, gates, receipt folder and before
      files, action runner with deadline and no-prompt settings, per-channel verify, HTTP and
      unchanged checks, catalog follow-up, receipt writing and the text report; done when the
      apply suite covers ok, refused, stale, failed, verify_failed and check_failed runs.
- [x] 5.2 Add the `plan` and `apply` verbs to `cli` with their options, `--json` and exit codes;
      done when the CLI suite covers a usage error and a successful plan.

## 6. Documentation

- [x] 6.1 Update `docs/architecture/product.md`, `docs/guides/upgrade.md`, `README.md`, `AGENTS.md`
      and `CHANGELOG.md` for the new verbs and the plan-and-apply contract; done when Prettier's
      check passes.
- [x] 6.2 Write `docs/decisions/dr-0004-plan-and-apply.md` for the phase-2 decisions above; done
      when `docs/decisions/README.md` lists it.

## 7. Verification

- [x] 7.1 Run `mise run check`; done when the suite, coverage, OpenSpec validation and Prettier
      pass.
- [x] 7.2 Have a reviewer who has not seen the Change review the whole diff; done when each
      finding is answered in code or in this design (reported 2026-12-19; answers in the design).
- [x] 7.3 Rehearse one upgrade and its rollback on this host through `plan` and `apply` for uv
      (a pinned tool), npm and mise; done when each rollback restores the saved receipt or config
      byte for byte and the evidence is named in the handoff (uv and npm 2026-12-19, mise 2026-12-23;
      the design names the mise candidate as staged).

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
- Reinstall the installed `toolchain` uv tool from the accepted checkout and add
  `~/.local/state/toolchain-management` to the backup sources.
