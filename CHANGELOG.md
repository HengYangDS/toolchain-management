# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/), and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- The `toolchain` command with the verbs `status`, `reconcile`, `census` and `export`, each report
  also as JSON, reading the host against the catalog.
- `catalog/policy.toml`: the source of the release age, the actors who may refresh Homebrew, and
  the owners of the software the catalog does not declare.
- `hold` on formula, cask, npm and uv entries: the reason the census gives for a version kept
  back.
- ETHOS governance, with the locked mise toolchain and the `bootstrap`, `check` and `fix` tasks.
- `toolchain plan upgrade|rollback` and `toolchain apply`: plan, digest-bound apply, gates, receipts
  with the before state, per-action verification, post-batch checks and catalog follow-up for uv
  tools, npm globals and mise global tools. `apply` never rolls back by itself.
- `catalog/policy.toml` accepts `age.advisories`, `execution.state_dir`, `[preflight]` and
  `[[checks]]`; `tools.toml` accepts `owner_exempt`, `moves_with` on uv, and `follows` and
  `allow_scripts` on npm entries.
- `toolchain plan upgrade` and `apply` cover Homebrew formulae and casks, one item per action,
  with the installed version and cask bundles verified after apply. A formula action probes its
  keg with `pgrep` and `lsof`; a cask action is refused while one of its apps is running.
- `toolchain plan rollback` offers a Homebrew formula rollback while the receipt's replaced keg
  stays in the Cellar: `brew uninstall --ignore-dependencies --formula <name>` then
  `brew link <name>`, verified against the previous version. A cask rollback is not offered.
- A plan action carries `commands`, run in order, and the receipt records each command's output,
  exit code and timing under `runs`.
- Cask entries in `tools.toml` accept `apps` and `paths` claims for bundles and paths Homebrew's
  artifacts do not name; `[[unmanaged]]` entries accept the same for what the owner declares.
- `toolchain status` discovers the `/Applications` apps and PATH executables that no claim covers
  or that a claim source could not be read for, and exits 1 while any remain.
- `toolchain plan upgrade` and `apply` cover pnpm globals: each outdated declared global is one
  action that runs the service's declared backup, installs the registry's latest version with
  pnpm and, when its LaunchAgent is enabled, restarts it and reads its health for the new
  version. `plan rollback` reinstalls the previous version, restarts the service and names the
  backup file the upgrade printed, to be restored by hand.
- pnpm entries in `tools.toml` accept a `service` table (`label`, `health`, `version_field`) with
  a `backup` table (`command`, `file_field`).
- `toolchain plan upgrade` and `apply` cover Go tools: each outdated declared tool is one
  action from the version its binary records to the module proxy's latest version, with its
  publish time and OSV Go advisories; apply verifies the binary's recorded version and `plan
rollback` reinstalls the previous version. A `tap:` target stays refused; taps are
  reconcile-only.
- `toolchain plan upgrade` and `apply` cover Mac App Store apps: each outdated declared app
  is one action running `mas upgrade <id>` from the installed version to the new version mas
  reports, refused while the app is running and while Spotlight indexing is off; apply
  verifies the installed version from the app bundle's `Info.plist`. No rollback is offered.

### Changed

- **The ETHOS pin is 0.3.0-beta.4** (OpenSpec Change `rebind-ethos-0-3-0-beta-4`): the pin
  in `.config/mise/config.toml` and `.config/mise/mise.lock` move from 0.3.0-beta.3.
- `README.md` names the reinstall (`uv tool install --force --offline
~/projects/toolchain-management`) that a Change landed on `dev` needs before the `toolchain`
  command on PATH carries it; the installed uv tool is a copy of the checkout.
- A mise global upgrade or rollback runs `mise -C <home> lock --global <tool>@<version>` before
  `mise -C <home> use --global <tool>@<version>` when the global lockfile exists or locked mode
  is on and the global config already requests that version, because mise then resolves `@latest`
  from the lockfile; when the config's request differs, the plan runs the `mise -C <home> use`
  alone, because `mise lock` would record the old request's specifier and the use then refuses
  the new one (receipt `20261229T060526Z-47d8583f`). Both commands run from the home directory,
  so a project's `locked = true` in the caller's directory does not refuse them (receipt
  `20261229T082244Z-0e8d2adc`).
- **The ETHOS pin is 0.3.0-beta.3** (OpenSpec Change `rebind-ethos-0-3-0-beta-3`): the pin
  in `.config/mise/config.toml` and `.config/mise/mise.lock` move from 0.3.0-beta.2, which
  brings the change-scope gate fix, the rebuilt-tag publication fix and the rule-derived
  selection reasons.
- **The ETHOS pin is 0.3.0-beta.2** (OpenSpec Change `rebind-ethos-0-3-0-beta-2`): the pin
  in `.config/mise/config.toml` and `.config/mise/mise.lock` move from 0.3.0-beta.1, which
  brings the pre-push hook fix and the transform repair.
- `toolchain plan upgrade` asks npm for outdated globals with `min-release-age` set to 0, as
  the census does, so a young npm release is planned with its publish time and judged by the
  age gate like the other channels; a named npm target says nothing newer only when npm
  reports none. An npm action's environment excludes only its own package from npm's release
  age, so a target the gate passed installs while its dependencies keep the age.
- `toolchain plan` — and the re-plan `toolchain apply` runs before its gates — reports package
  manager output that is not the JSON or TOML it reads as a command error naming the command,
  exit 2, instead of a traceback; census and reconcile report the same output as a channel
  error.
- A Homebrew plan reads `brew outdated --json=v2` once for formulae and casks; the plan
  report, the proof-bound gate, the mise global listing, the channels that offer no rollback
  and the uv receipt lookup each keep one condition, one name, one table or no silent
  fallback.
- The mise channel lists the global tools with `mise -C / ls --global --json`, so a global
  tool that the caller's directory also pins in its own mise config is no longer hidden from
  `toolchain reconcile` and the plan.
- The repository runs ETHOS 0.3.0-beta.1: `.config/mise/config.toml` declares it in place of
  0.2.0, and native `mise lock` holds it with the same three platforms. `openspec/config.yaml`
  gains the paradigm's shared design rule on derived measures and protected outcomes. The
  third-party tools move to the latest stable releases the 24-hour age admits: uv 0.14.0,
  ruff 0.17.8, node 26.15.1; `uv.lock` moves pygments to 2.21.1. No requirement of a
  specification changes (`skip_specs`).
- A uv upgrade or rollback passes the receipt's `python` as `--python` while it is usable: a
  version request such as `3.12` as recorded, or an absolute path while it is an executable file.
  When a recorded path is not an executable file, uv chooses its default interpreter and the
  action's notes say so;
  before, a receipt pointing at a removed Homebrew Cellar path stopped the plan at its first action.
- A plan names each target of the request that does not move, with the reason; before, only uv tools
  had one, and an npm global whose new version was too young was left out in silence.
- A named npm global, formula or cask that is declared but not installed is refused, as in the other
  channels.
- The `app-running` gate refuses for a process that runs a program or script from the app. A process
  that only names the app in a later argument no longer refuses the batch.
- An npm, uv, pnpm, mise or Go upgrade plan holds no action whose target has an older release number.
  npm's own release age could make its latest older than a young installed global, and a yanked uv
  tool could be planned back.
- The npm census lists the newest release with its age, whatever `min-release-age` npm is configured
  with.
- The memory gate compares swap used with the declared limit alone. It also applied 80% of the swap
  total, which macOS shrinks, so a small swap file could refuse an apply.
- A uv tool whose receipt keeps an old `exclude-newer` cutoff is no longer left out of the census and
  the plan: the census asks uv for the newest release of all, the plan for the newest one past the
  release age.
- A held uv tool's reason mentions named packages only when the request names one.
- Another version of a tool, global, app or cask that a confirmed plan does not move no longer makes
  the plan stale. A plan with a formula action still goes stale when another formula becomes
  outdated, because `brew upgrade` moves outdated dependents too.
- A Homebrew publish time is that of the version Homebrew offers, not of a later version that has
  since reached the tap.
- A uv plan holds no action when its compile changes nothing, moves a named `--package` while its
  tool is held, fails when the installed tool is itself younger than the release age, and names each
  held tool with its reason.
- An App Store upgrade is verified from the app bundle's `Info.plist` instead of mas's list,
  which gave no version for an app just upgraded, so a completed upgrade no longer stops the
  batch as `verify_failed`. A plan is refused when mas names no path for the app.
- Any error while verifying an action is recorded as a failed verification, so the receipt is
  closed instead of staying at `running`.
- A receipt's `started_at` for a command is the time the command started, not the time it ended.
- A uv plan moves only
  named `--package`s when the release-age window holds the tool, takes the catalog follow-up's
  `spec` from the receipt's own main requirement when only packages move, and fails when a
  carried package has no exact pin in the compile output.
- A uv upgrade records its catalog follow-up: when the catalog's declared requirement or
  `with` list differs from the receipt the upgrade will write (including an entry with no
  `spec`), the action carries the `spec` and `with` to set and `apply` prints it.
- The upgrade guide's Hindsight checks name the D-42 bound that an upgrade drops and who
  re-applies it, and the C-33 commands point at `~/projects/memory-ops/hindsight`.
- A uv install names one package and passes every further receipt requirement with
  `--with`, the tool's own requirement first, so a receipt holding `with` packages
  installs and replays.
- A uv move's named packages pass an exact receipt pin: a package named by `moves_with`
  or `--package` has its exact `==` pin dropped from the compile input, and the install
  command pins it to the version the compile resolved.
- A uv upgrade's target is the newest version the release-age window allows: the tool's
  requirement is resolved unpinned under the window, so a newest release younger than the age
  waits for the next pass instead of failing `toolchain plan upgrade`, and an installed
  version younger than the age is not moved back.
- The output of the commands the product runs is read as UTF-8 with replacement for bytes that
  are not valid UTF-8, so a gate reading `lsof` no longer fails on such output.
- Homebrew verify reads the newest installed version from `brew info --json=v2`, so an upgrade
  that keeps the replaced keg verifies the target version.
- The declaration and the local wheels moved to `catalog/`; relative paths in it resolve against
  that directory.
- Brewfiles are printed by `toolchain export` with absolute wheel URLs, instead of being tracked.
- Reports are in English.

### Removed

- The scripts `libexec/tools-manifest.py` and `libexec/supply-census.py`, replaced by the command.
- The census's Skills channel; Skills are owned by their own session.
- The dated host record, the inventory, the 2026-12-17 committee papers, research, plan and
  explainer, kept as local evidence; their lasting decisions are records under `docs/decisions/`.
