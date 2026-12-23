---
subject: toolchain-management:guide:upgrade
role: how-to
state: canonical
relations:
  part_of: ../README.md
  constrained_by: ../decisions/dr-0003-governed-product.md
---

# Upgrading the host's software

Use this when the host's software is brought to its latest stable releases.
The upgrade and check commands below were run on this host on 2026-11-18; of the rollback commands the npm global (2026-12-18), mise global, uv tool (2026-12-19) and Homebrew formula (2026-12-20) ones have been run, see [Not verified](#not-verified).
What changed that day is in the dated host record, kept as local evidence in `~/projects/handoffs/toolchain-management-history/supply-chain.md`.

It covers what this Mac installs outside any repository: Homebrew formulae and casks, uv tools, npm and pnpm globals, the mise global tools, App Store apps and the Command Line Tools.
It does not cover the sources that `toolchain status` lists as owned elsewhere, such as repository dependencies or macOS itself.
The `toolchain` command reads the host, and its `plan` and `apply` (see [the README](../../README.md)) run a change after a shown plan and the owner's yes for uv tools, npm globals, mise global tools, pnpm globals, Go tools, App Store apps and Homebrew formulae and casks. Each step in [Order](#4-order) names the product command that does the work and the native command the plan runs. What stays typed by the session that owns the channel: taps (the catalog declares them and `toolchain reconcile` checks them, but `plan` neither adds nor removes one), Command Line Tools, and self-updating casks whose own updater is the official source. `toolchain plan rollback <receipt>` prepares the undo for every channel that offers one, see [Rollback](#rollback): uv tools, npm globals, mise global tools, pnpm globals, Go tools and Homebrew formulae while the replaced keg stays in the Cellar; a Homebrew cask and an App Store app have no rollback.

## Who upgrades

Three parties upgraded this host within three hours on 2026-11-18: an agent session, the owner's own shell, and ETHOS's sessions for the repositories.
Nothing broke, but two installs were cut off and one result was reported wrong.

- One party runs a pass. If the owner asks an agent session, that session runs it and the owner's shell stays out until the session reports. If the owner runs it, sessions do not.
- Before reporting who changed something, read the shell history: `atuin search --after '<time>' brew`. The owner's commands are there; an agent session's are in its own transcript.
- Host Homebrew installs and upgrades belong to the Claude Code session 工具链管理, named 软件供应链 when the owner gave it Homebrew (the owner's word of 2026-11-26 15:19, relayed by the ETHOS repository session: 「homebrew 交给 claude 软件供应链会话负责」); other sessions send it their needs. It replaces the 2026-11-04 rule that gave them to Codex thread 019f73f9, now archived. The owner's own shell is not bound by it. The CI macOS guest's Homebrew is separate and changes only on the owner's word for a guest change.
- Before a Homebrew upgrade: no ETHOS full proof that binds a host tool may be running (ask the session whose proof it is); run it with `HOMEBREW_NO_INSTALL_CLEANUP=1` so the previous keg stays for a rollback. Host tools that proofs bind: Mise, rsync 3 (the films' `deliver`), uv (ETHOS's ty gate outside a Mise environment).

## 1. Preflight

Stop if any check fails.

| Check                                        | Command                                                                                                                                                                                           | Pass                                                                                                                                |
| -------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| Who may run it                               | Which actor executes this step, and is that actor allowed to?                                                                                                                                     | An actor the approval layer will actually let through, decided before the batch                                                     |
| No running work uses what the batch replaces | `ls "$HOME/Library/Application Support/ethos/host-admission/v1/"`, each ticket's process tree, and `lsof -nP -d txt` against the kegs the batch replaces or `brew cleanup --dry-run` would remove | Empty queue, or no running process executes a binary the batch replaces or removes                                                  |
| Memory                                       | `sysctl vm.swapusage kern.memorystatus_vm_pressure_level`                                                                                                                                         | Within the limits of rule 9 of "Host admission" in the shared rules (`~/projects/agent-rules/rules/AGENTS.md`), read again at entry |
| Other sessions' windows                      | Ask every session whose lanes call host `uv`, `git`, `clang`, `node` or `mise`                                                                                                                    | A GO from each for the batch that replaces those tools                                                                              |
| Homebrew healthy                             | `brew doctor`                                                                                                                                                                                     | "Your system is ready to brew."                                                                                                     |
| Snapshot                                     | `brew list --versions`, `brew list --cask --versions`, the uv tool receipts                                                                                                                       | Saved in a dated folder under `~/projects/handoffs/`                                                                                |

A user-session restart ends every running install.
On 2026-11-18 swap reached 88 of 89 GB and the session restarted at 10:26, cutting off two installs.

**The queue check is about what runs, not whether the queue is empty.** At night the queue is seldom empty: from 20:0x on 2026-12-13 to 02:00 on 12-14 it never was, and the uv and ty upgrade waited six hours for nothing. Neither ticket then used Homebrew's `uv` or `ty` (the ETHOS proof ran mise's uv; the other ticket was the nightly Hindsight job), so the batch ran at 02:02 once the process trees and `lsof -d txt` showed that. A process keeps running when its keg is removed: a di-effect job started five days earlier from the uv 0.13.13 keg, deleted by an earlier cleanup, was still alive after this batch and its cleanup.

**Read the memory check at entry, not earlier.** Rule 9 says "A reading more than two minutes old at entry is read again". On 2026-12-06 two readings taken 6 min 49 s before a ticket entered the queue were carried in unchanged; they happened to still hold, and the keeper re-read them at entry anyway. A reading is taken in the same command that queues the ticket, after `ethos host run` prints its own line, and both values go into the START line.

**A ticket's command runs in the repository's own toolchain.** The rule lives once, in `~/projects/agentic-workstation-notes/libexec/toolchain-run.py`: a repository that declares a mise config runs its command through `mise x --` at the root, and one that declares none runs it as written in the caller's directory. The script matches the places where mise reads a config at the root, not a list of names, so every environment and local form counts; a declared config with no mise on PATH exits 11 and nothing runs; `queue-ticket.py` and `host-ticket.zsh` ask on the caller's PATH before the ticket is queued, and the lane driver's proof step and `rebind.zsh` read the child's refusal from its stderr. The reason is the host runner's own PATH, where the host's Node can drift from the repository's `devEngines` pin: on 2026-12-12 a proof's `npm run generate` failed in 0.19 s meeting Node 26.15.0 against a pin of 26.14.0. Every ticket entry goes through that script: `~/projects/agentic-workstation-notes/libexec/queue-ticket.py` wraps both the command and its precheck, the lane driver's proof step and `rebind.zsh`'s prove mode pass their child through it, and `ethos-lane/host-ticket.zsh` does the same. `queue-ticket.py` records `toolchain mise` or `toolchain host PATH` on its QUEUEING line. A ticket queued by hand outside these entries writes the wrap itself, and runs it from the root whose config it wants: `python3 -I ~/projects/agentic-workstation-notes/libexec/toolchain-run.py --root <root> -- <command>`. `mise x` installs a pinned tool that is absent before it runs the command, so a precheck may download.

**A repository that pins no ETHOS still queues through `queue-ticket.py`.** The host queue belongs to the host, so `queue-ticket.py` takes the `ethos` that mise resolves at the root and otherwise the one on the caller's PATH, names which on its QUEUEING line (`(mise)` or `(host PATH)`), and checks rules 4 and 9 the same way for both; it refuses with 6 only when there is neither. This host has no `ethos` on PATH (`command -v ethos` found none on 2026-12-13), so the caller names one for the call: `mise x github:HengYangDS/ethos@<version> -- python3 -I ~/projects/agentic-workstation-notes/libexec/queue-ticket.py --root <root> …`. On 2026-12-13 the keeper found local-models, which pins none, refused there and queueing through a bare `ethos host run`, past both checks.

**A hold on host binaries is enforced by Homebrew, not only by message.** When a session asks that `uv`, `git`, `node`, `mise` or the compiler not change for a window, run `brew pin <formulae>` for the window and `brew unpin` at its GO; `brew upgrade` skips pinned formulae for every caller, including agents that never received the message. On 2026-11-19 a Codex thread moved Mise inside such a window because the hold was sent to one session only (proposed by the ETHOS 仓库纳管 session the same day). `brew pin --cask` pins a cask the same way (Homebrew's own help on this host).

Send the sessions a START line before a batch that replaces `uv`, `git`, `clang`, `node` or `mise`, and a DONE line with the new versions after it.

**Host-software installs and upgrades need the owner to name the package.** On 2026-12-05 23:35 a scheduled run's `brew reinstall abseil node` was refused by Claude Code's auto permission mode — the task's own prompt does not count — and on 2026-12-06 01:47 a scheduled run's `uv tool install --force 'inspect-ai==0.3.295'` was refused the same way, logged as "Destructive or Unwanted Actions". Both stopped there; nothing was bypassed or retried. Adding a permission preamble to one task fixed only that task, which is why the check now sits here: any step whose actor is an unattended run is planned as a read plus a report, and the install waits for the owner's own message naming the package. A task that would be refused is not written.

## 2. What is outdated

`toolchain plan upgrade` with no target reads every channel the product covers and writes one plan of the outdated declared items, with each target's publish time and holds; it changes nothing. `toolchain census --actor host-supply-chain` lists newer versions with their age against the declared release age and the reasons they are held; it covers Homebrew, uv and npm, and `--actor host-supply-chain` refreshes Homebrew's metadata first, the role that owns the host's Homebrew in `catalog/policy.toml`.

```bash
toolchain plan upgrade
```

```bash
toolchain census --actor host-supply-chain
```

The native lists below give the raw detail of each channel:

```bash
brew outdated --verbose
```

```bash
brew outdated --cask --greedy --verbose
```

```bash
uv tool list --outdated
```

```bash
"$(mise which npm)" outdated -g
```

```bash
pnpm outdated -g
```

```bash
mise outdated --global --bump
```

```bash
mas outdated
```

```bash
softwareupdate -l
```

For a tool outside the package managers (`~/.local/bin`, a vendor installer), run `which -a <tool>` and resolve each hit's real path before reading its version: the first hit is the live install, and a second hit is a second installation owner to retire. On 2026-12-09 the census read Junie's self-managed launcher at 4231.3 while PATH ran the Homebrew cask.

For a Python tool, the environment that counts is the one the running process loaded. Follow the launcher or shim to its interpreter, or read `lsof -p <pid>` for site-packages; a repository's `venv`/`.venv` may be stale or test-only, and installing into it changes nothing at runtime. Resolve this before any version report or upgrade. (Moved here from the retired `agent-workstation-status` Skill on 2026-12-15.)

`brew outdated --cask --greedy` also lists apps that update themselves (Claude, Chrome, Ollama, Setapp, Trae).
Read the installed version from the app before upgrading one: its cask record is often behind the app.
Before listing such an app as waiting on the owner (a password, an installer window), compare its installed bundle with the cask's package (`brew fetch --cask`, unpack aside, hash the files): on 2026-11-24 Sogou was put to the owner for a day although it was already 625c, byte for byte.
When Homebrew has not yet taken a release of such an app, the app's own updater is the official source: on 2026-11-24 Ollama had already downloaded 0.40.18 to `~/Library/Caches/ollama/updates/`; its SHA-256 equalled the GitHub release asset's `digest`, it was unpacked aside, checked with `codesign --verify --deep --strict` and `spctl -a`, and swapped in after every Ollama process had exited (no pull running, no slice running), the old bundle kept for rollback.

Skills belong to the SKILLS session, and are not upgraded through this guide.

## 3. Hold a release for the declared age

The age is declared in one place: `minimum_release_age` under `[settings]` in `~/.config/mise/config.toml`.
It is `"24h"` since 2026-11-19 13:11, on the owner's word 「全局性地，把所有工具更新等待时间，从 72h 改为 24h」 (13:09); it was `"72h"` from 2026-11-18 17:53. The owner's reason, said to the ETHOS repository session: 「72h 太长了，影响迭代」. Each governed repository writes its own age; one that writes none takes ETHOS's base default of 24 hours (the owner's word, relayed by the ETHOS repository session).
A release younger than that waits for the next pass. A release that fixes a published advisory does not wait (the owner's word of 2026-11-18, relayed by the ETHOS product session: 「照旧不等，但在配置里留一行点名的例外，带公告编号，修复装上后删掉」): add one line for that tool to `minimum_release_age_excludes` with the advisory's identifier in a comment, and remove it once the fix is installed, because the list names a tool and not a version. Nothing already installed is moved back to satisfy the age.
The owner's own repositories and tools are exempt (the owner's word of 2026-11-18, relayed by the ETHOS repository session: 「同意，自家仓库和工具都不受 72 小时限制」): Mise's `minimum_release_age_excludes` lists `github:HengYangDS/architecture-publisher`, the only such tool the host installs through a resolver with an age.
Read the value; do not write the number into a command or a script:

```bash
age=$(mise settings get minimum_release_age)
```

The forms below assume the value is written in whole hours, as it is now (`24h`).

| Manager   | How the age is applied                                                                                                                                                                                                                                                                                                                                 |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| mise      | By Mise itself: `mise latest`, `mise outdated` and range resolution skip younger releases. Exact versions and versions recorded in `mise.lock` are not filtered                                                                                                                                                                                        |
| uv tools  | `uv tool upgrade <name> --exclude-newer "${age%h} hours"`. uv stores the span in the tool's receipt and re-applies it on every later `uv tool upgrade`, including `--all`. If the declared age changes, run it again per tool                                                                                                                          |
| npm       | By npm itself since 2026-11-19 02:36: `min-release-age` in `~/.npmrc`, in days derived from the Mise value (`$(( ${age%h} / 24 ))`). `npm outdated -g` and fresh installs skip younger releases; `npm ci` on a lock in step is not filtered. A package installed before the line may show a Wanted lower than Current: leave it, nothing is moved back |
| pnpm      | The plan reads the registry's publish time for the target version and its age gate holds a younger release. By hand: `pnpm view <name>@<version> time --json`                                                                                                                                                                                          |
| Go tools  | The plan reads the module proxy's publish time for the target version and its age gate holds a younger release                                                                                                                                                                                                                                         |
| App Store | None: the App Store names no publish time. A mas action is exempt from the age, and the plan notes it                                                                                                                                                                                                                                                  |
| Homebrew  | No setting. The plan reads the merge time of the newest commit to the formula or cask file and its age gate holds a younger release. A plain `brew upgrade` holds nothing back: the owner's shell installed same-day releases that way at 18:05 and 19:54 on 2026-11-18, so do not plan a later session upgrade for a Homebrew release                 |

What was checked on 2026-11-18:

- **Mise.** In an isolated store under `"72h"`, a locked exact pin one day old installed (`MISE_LOCKED=1 mise install`, exit 0) and `mise lock` left the lockfile unchanged; `mise latest uv` gave 0.13.8, not the one-day-old 0.13.9. Mise applies the user-level value in every checkout that declares none; on `dev` that day nine governed repositories declared none. The owner's direction for the repositories is 72 hours as well (relayed by the ETHOS sessions), and each repository's keeper adds its own declaration.
- **uv.** Six unpinned tools carry a three-day span in their receipts. There is no user-level uv value, and there must not be one: with a user-level `exclude-newer`, `uv lock --check` fails on every existing lockfile ("Resolving despite existing lockfile due to addition of global exclude newer"), whatever the package ages. Each repository declares the value itself and relocks; 31 checkouts here hold a `uv.lock`.
- **npm.** `npm ci` on a lockfile in step with its manifest is not filtered by `min-release-age`: with `--min-release-age=3` it installed locks holding releases published that day and the day before. Only fresh resolution is filtered. The owner decided on 2026-11-18 (「ETHOS 发布后加」) that the host gets a user-level value after ETHOS's landing; the ETHOS product session sent GO at 02:3x on 11-19 and the line was added at 02:36 with `npm config set min-release-age 3 --location=user`. Checked from scratch projects in their own directories, with npm 12.2.3 (Mise) and 11.20.0 (Homebrew node): a fresh `npm install hono` resolved 4.13.18 (8 days old), not 4.13.19 (54 hours); `npm ci` on a lock holding 4.13.19 installed it, exit 0. pnpm 12.21.0 reads the file without warning. No owner npm package needed `min-release-age-exclude`. Backup and results: `~/projects/handoffs/2026-11-18-host-upgrade/npm-release-age/`.

## 4. Order

Run one batch at a time and finish its checks before the next.

1. **Homebrew formulae**, one item per action: `toolchain plan upgrade formula:<name>`, then `toolchain apply <plan> --expect-digest <digest> --actor host-supply-chain`. The plan runs `brew upgrade --formula <name>` with the native no-prompt settings; apply verifies the installed version and refuses while a process runs from the keg. This batch can replace `uv`, `node`, `mise` and `git`, so it needs the GO from step 1. A formula pinned by Homebrew is a hold.
2. **Casks whose app is not running**: `toolchain plan upgrade cask:<token>`, then `toolchain apply` the same way. The `app-running` gate runs `pgrep -f "/Applications/<App>.app/Contents/"` on every bundle the cask names and refuses the batch while one matches, helpers included; leave a running app for its own updater or for the owner. The plan says no rollback is offered.
3. **uv tools**: `toolchain plan upgrade uv:<name>`, then `toolchain apply` the same way, one tool per action. The tool's own requirement is the one package argument of `uv tool install`; other requirements of the receipt go with `--with`. The plan resolves the new pins with the tool's own Python, options and release-age window, notes each dependency that moves, and the apply checks the receipt and freeze against the resolved pins; the target is the newest version the window allows, so a release younger than the age waits for the next pass and the plan holds no action for that tool. A tool with an exact pin stays held, see [Pins and holds](#pins-and-holds). Do not use `uv tool upgrade --all` for a pinned tool; it does nothing for one.
4. **npm globals**: `toolchain plan upgrade npm:<name>`, then `toolchain apply` the same way. The action runs the mise-pinned npm's install, with `--allow-scripts` only for an entry that declares it; never an unscoped `npm update -g`. By hand: `"$(mise which npm)" install -g --allow-scripts=<name> <name>@<version>` for a package that needs its install script, without the flag otherwise.
   npm 12 blocks an install-time script that `allow-scripts` does not cover (its warning names the package): list the allowed packages in the user `~/.npmrc` with `npm config set allow-scripts <a,b> --location=user`, then run the blocked script with `npm rebuild -g <name>` (for a dependency, `npm rebuild <dep>` in the package's directory). On 2026-12-22 `oh-my-codex` and `esbuild` were allowed this way.
5. **pnpm global** (Paperclip): `toolchain plan upgrade pnpm:paperclipai`, then `toolchain apply` the same way. The plan backs up the database with the command the catalog declares, installs the registry's `latest` version with pnpm in the toolchain work folder, restarts `ing.paperclip.paperclipai` when its LaunchAgent is enabled and reads `/api/health` on port 3100 for the new version; a failed backup stops before the install. The plan targets the registry's `latest` dist-tag, so a nightly, canary or beta release that becomes `latest` would be taken.
6. **Go tools**: `toolchain plan upgrade go:<name>`, then `toolchain apply` the same way. The plan
   installs the module proxy's latest version with `go install` and apply verifies the version the
   binary records; rollback reinstalls the previous version.
7. **mise global tools**: `toolchain plan upgrade mise:<name>`, then `toolchain apply` the same way. The action runs `mise use -g <tool>@<version>` and apply verifies the installed version and the requested version. By hand: `mise use -g <tool>@<version>`.
8. **App Store**: `toolchain plan upgrade mas:<name>`, then `toolchain apply` the same way. The plan
   refuses while the app is running or Spotlight indexing is off and offers no rollback; a TLS
   error is temporary, so plan and apply again once. Apply verifies the version in the app bundle. By hand: `mas upgrade <id>` while the app is
   closed.
9. **Command Line Tools**: `sudo softwareupdate -i "<label>" --agree-to-license` in a terminal tab, after a GO from every session whose lanes use `/usr/bin/git`. It needs the owner's Touch ID.

Taps are not upgraded and not a plan target: `toolchain reconcile` lists a declared tap that is missing, and adding or removing one stays `brew tap` or `brew untap` by hand until the product has an install or uninstall verb.

## Pins and holds

A version kept back is declared with its reason as `hold` on its entry in `catalog/tools.toml`, and `toolchain census` reports it with that reason, beside the pins Homebrew and the uv receipts hold. npm itself is the npm channel's runtime and moves with whatever installs it.

A `hold` is also a gate: `toolchain apply` refuses a batch that moves a held entry. When the owner asks to move one, a Change lifts its `hold` first; after the apply, a Change sets the entry's `spec` and `with` to the installed versions and restores the `hold`.
The table below keeps how each kind of pin is moved.

| Item                                         | Rule                                                                                                                                                                                                                                                                                                                                                                                                                    |
| -------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| uv tools with exact pins                     | Resolve new pins with `uv pip compile` using the tool's own Python and options, starting from a copy of the previous pins as `-o` and naming only the packages that should move with `--upgrade-package`; never add `--prerelease allow` (on 2026-11-25 it pulled 10 prereleases into the Hindsight pins). Compare advisories before and after, then `uv tool install --force '<name>==<version>' --constraints <file>` |
| `browser-use`                                | Keep the override `pillow==13.0.0`: its own pin, Pillow 12.3.0, has 62 advisories                                                                                                                                                                                                                                                                                                                                       |
| `bilibili-cli`, `files-to-prompt`, `rdt-cli` | No version pin. Their receipts carry a 24-hour window (`exclude-newer-span = "PT24H"`), so a plain `uv tool upgrade <name>` is enough                                                                                                                                                                                                                                                                                   |
| `arize-phoenix`                              | Four OpenTelemetry packages it needs publish only betas (0.67b1 on 2026-12-11). Resolve and install with `--prerelease disallow` plus `--prerelease-package <name>=if-necessary` for exactly those four; the receipt keeps them. Never `--prerelease allow`                                                                                                                                                             |
| Ruby's default gems                          | Move with Ruby                                                                                                                                                                                                                                                                                                                                                                                                          |
| Claude plugin marketplaces                   | `superpowers-marketplace` is pinned to a commit; `claude-plugins-official` has `autoUpdate: false` in `~/.claude/settings.json` since 2026-11-18. Move either one deliberately, as described in `~/projects/handoffs/toolchain-management-history/supply-chain.md`                                                                                                                                                      |

## Steps that have bitten

- **Proposing a removal.** Before a tool, image, model or environment goes to the owner as removable, read who uses it: pins in repositories (`rg` over `~/projects/*/.config`, CI files and lockfiles), agent configs, `docker ps -a --filter ancestor=<id>`, running processes, and the last 30 days of shell history and agent transcripts. Present the candidate with that evidence. On 2026-11-18 a Renovate image went to the owner as "superseded" while two repositories pinned it.
- **Retiring an installed version.** Before removing a version's own folder (a mise install under `~/.local/share/mise/installs/<backend>/<version>`, a Cellar keg, a uv tool environment), search for its absolute path where a pin in a repository does not show it: `~/Library/LaunchAgents/*.plist`, the files that `~/.local/libexec/agent/` links to, and `~/.config`. On 2026-12-18 an ETHOS version was retired after the repositories' mise configs were checked, while a nightly job's configuration still named its executable by path; the job stopped for 28 hours. A launchd job's `EnvironmentVariables.PATH` is written when the job is registered, so a folder in it can outlive its version: on 2026-12-19 the Multica daemon's PATH still began with a removed architecture-publisher version.
- **Playwright.** `playwright install` deletes every browser build in `~/Library/Caches/ms-playwright` that no registered install claims. Before running it, list the builds each install expects (`find … -name browsers.json -path '*playwright*'`); afterwards restore the others through each consumer's own `playwright-core/cli.js install`. On 2026-11-18 the Codex runtime, rea-agents and an Architecture Publisher checkout lost their builds this way.
- **Paperclip.** `toolchain plan upgrade pnpm:paperclipai` runs the catalog's backup command first: `~/Library/pnpm/paperclipai db:backup -c ~/.paperclip/instances/default/config.json --filename-prefix paperclip-pre-upgrade --json`. A by-hand run needs the same backup before `pnpm add -g paperclipai@<version>`, then `launchctl kickstart -k "gui/$(id -u)/ing.paperclip.paperclipai"` and reading `/api/health` on port 3100 until it reports the new version.
- **Hermes.** Since 2026-12-07 it runs stock releases with no local commit: the two carried defects still reproduce on v0.23.6, but this host's data never triggers them (no list entry in `config.yaml` carries a comment, and no session has ended by a local reset), so the carry was dropped (`~/projects/handoffs/toolchain-management-history/supply-chain.md`, Hermes 0.23.2). `hermes update --yes` restarts the gateway drain-first; after an update that moves a platform out of core, restart the gateway once more (`hermes gateway stop`, then `hermes gateway start`) so it loads the new plugin, and check `hermes status` lists every platform. Before carrying a patch again, show that this host's data triggers the defect. Do not use `hermes gateway restart` while the gateway runs without its LaunchAgent: it restarts it in the foreground of the calling shell.
- **Hermes skills.** `hermes skills repair-official <name> --restore` leaves its backup in `~/.hermes/skills/.restore-backups/`, where Hermes still scans for skills, so the name becomes ambiguous. Move that folder out of the skills tree right after.
- **Upgrading a running app.** A quit request is not a quit. On 2026-12-14 Ollama's AppleScript quit was refused (-128); Homebrew then replaced the bundle underneath the running 0.40.21, the client reported a version mismatch, and the app plus `ollama serve` had to be stopped with SIGTERM. Read the process (`pgrep -x <App>`, plus the app's helper processes) and upgrade only when it is empty; after reopening, read the version back (`<App> --version` or the app's own endpoint).
- **`npm ci --prefix`.** Run npm against a project from the project's own directory. `npm ci --prefix <dir>` started elsewhere does not treat the lockfile as that project's own: it ends with `EUSAGE`, or resolves the manifest afresh. A test run that way on 2026-11-18 wrongly showed `npm ci` failing under a release age.
- **A stalled download.** Stop it at its deadline. Homebrew keeps the partial file and resumes on the next run.

**Apps that rewrite agent hooks.** Upgrading Orca rewrote nine Codex hook commands on 2026-11-18. After a cask upgrade, and at each daily review, compare the agent configuration files with last night's backup, keys sorted so that a rewrite in another key order does not show as a change:

```bash
f=~/.codex/hooks.json; o=$(kopia --config-file ~/.config/kopia/repository.config snapshot list "$f" --json | jq -r '.[-1].rootEntry.obj'); diff <(kopia --config-file ~/.config/kopia/repository.config show "$o" | jq -S .) <(jq -S . "$f")
```

The same works for `~/.claude/settings.json`. On 2026-11-18 it showed the Orca rewrite, three disabled plugins and the marketplace entry, and nothing else.

## 5. Checks after each batch

- If Spotlight indexing is off (`mdutil -s /` reads `Indexing disabled`), `brew bundle check` reports every `mas` entry as "App … needs to be installed": `mas` finds App Store apps only through Spotlight, and `mdfind 'kMDItemAppStoreAdamID > 0'` is empty. Those lines then mean nothing; check instead that each declared app exists under `/Applications` (two carry different bundle names: Brewfile `iMovie 剪辑` → `iMovie.app`, `WPS Office` → `wpsoffice.app`). On 2026-12-15 an off period between 08:06 and 08:37 produced all 21 lines, and `sudo mdutil -i on /` plus `/System/Volumes/Data` restored them without rebuilding the index.
- The tool starts: `<tool> --version` or `--help`.
- A service answers: Hindsight `/health` (9077), and Paperclip `/api/health` (3100) when its LaunchAgent is enabled (`launchctl print-disabled "gui/$(id -u)"` lists `ing.paperclip.paperclipai`).
- After any Hindsight or coding-agents plugin upgrade, the local date validator still works (C-33): its tests pass with Hindsight's own Python (`"$HOME/Library/Application Support/uv/tools/hindsight-embed/bin/python" -I -m unittest discover -s ~/projects/memory-ops/hindsight -p 'test_*.py'`); `~/.hindsight/profiles/coding-agent.log` shows `Loaded operation validator: TurnTimeValidator` after the restart; and within an hour `/usr/bin/python3 -I ~/projects/memory-ops/hindsight/date_audit.py 1` exits 0. A plugin release that changes its turn lines or a server release that changes `OperationValidatorExtension` shows here first.
- A Hindsight upgrade installs the stock files and drops the D-42 bound: on 2026-12-22 the `hindsight-embed` 1.3.3 upgrade replaced the bounded 1.3.2 `hindsight_api/engine/consolidation/consolidator.py` (`bb9296f1…`) with stock 1.3.3 (`cbd86fb4…`), and `_build_fact_response_model` lost the `observation_count` bound. The memory-ops session, which owns Hindsight, re-applies the bound after the upgrade, so check the file's hash against its recorded bounded file before calling the upgrade done; D-42's removal condition asks for a check before each upgrade.
- An app's signature holds: `codesign --verify --deep --strict /Applications/<App>.app`. A failure inside a constrained sandbox is not by itself proof that the installed bytes are damaged: bind the exact file hash and the verification context; use an already authorized native host read-only check where one exists, otherwise mark the signature unverified. Do not weaken the sandbox or reinstall as automatic recovery.
- A tool with pins holds them: `uv pip freeze --python <tool>/bin/python` equals the constraints file.
- After any `apply`, `toolchain reconcile` agrees on all 9 channels. The apply prints a catalog follow-up for each entry the receipt leaves different from the catalog: a mise entry with another version, and a uv entry whose `spec` or `with` differs from the receipt after the upgrade (including an entry that had no `spec`). Apply does not write the catalog; a catalog Change moves the entry.
- Known advisories did not grow: scan the four package folders (`~/Library/Application Support/uv/tools`, `/opt/homebrew/lib/node_modules`, `~/Library/pnpm/global`, `~/.hermes/installs`) with `GRYPE_DB_AUTO_UPDATE=false grype "dir:<folder>" -o json --file <out> -q` and compare Critical and High with the last scan; 90 seconds for all four on 2026-11-18. First `grype db status` must say `valid`, else `grype db update`: Grype refuses a database older than five days, and `-q` hides that refusal behind an empty output file (2026-11-24: the database was from 11-16, so scans since 11-21 were empty).
- Nothing else moved: `git status` in any checkout a tool could reach, and the modified time of `~/.codex/hooks.json` and `~/.codex/config.toml`.

## 6. Close

1. The lists in step 2 are empty, apart from the holds above.
2. `toolchain status` exits 0: every `/Applications` app and PATH executable is claimed, and every claim source was read. Declare in `catalog/tools.toml` every installed item `toolchain reconcile` reports as not declared, once its installer and owner are known, and move the `spec` (or `version`) of every declared entry it reports as differing, because upgrading a pinned uv tool does not change the catalog by itself; land that change, then `toolchain reconcile` exits 0. `brew bundle check --file=<(toolchain export brewfile) --no-upgrade` prints "The Brewfile's dependencies are satisfied." With `brew doctor` before it, this closes every install, one done for another session included; and before installing from a tap, read why it was last removed, in the entry's `note` and the host record. On 2026-12-15 steipete/tap was added back for two Skills without that read, though it had been removed on 12-14 to clear a `brew doctor` warning. `check --no-upgrade` still passes when the catalog lags, since it ignores what is not declared; `toolchain reconcile` lists the gap.
3. Record the pass in the local evidence of its day under `~/projects/handoffs/`, and land any catalog change.
4. Send DONE to each session that gave a GO, with the versions of the tools it uses. Read the START you sent first: where it named a rollback (an old keg kept, a copy saved) and a later step removed it, the DONE says so, why, and where the old version can still be had. On 2026-12-14 a START said the old uv and ty kegs stayed for rollback and the closing `brew cleanup` deleted them; the keeper caught it.
5. Report what was held and why, read from the commands at report time, not from the pass's own logs. The same holds for the evidence of the pass and for anything reported: a sentence that states why carries the command or path that shows it, in the same line or the line above; a cause not yet checked says what would check it and is not written as a cause; nothing that states why is pushed or reported before that read. On 2026-12-04 three such sentences went out before their check (errors 117-119), the same habit as 11-30, 12-02 and 12-03, each time corrected only at the instance. On 2026-12-05 the same family ran nine times in one day with two reaching the outside — errors 120, 122, 125, 126, 128, 130 and 131, plus two after midnight; 125 was told to the owner before it was checked, and 130 was pushed and turned CI red. That is nine against 12-04's nine: a declared line changed nothing. Two other errors that day came from a step taken without reading the rule or the interface that governs it — a `grep -r` over `~/.codex` (121) and a task that would be refused its own `brew reinstall` (132). Before a step, read what governs it: the search scope, the CLI's own `--help`, the destination path set, the repository's pinned tool version, and who is allowed to run it. In an ETHOS lane the same holds for proofs and archives: run `ethos prove --readiness --execute` before a proof ticket is queued, and read one archived Change of the same kind before archiving (errors 187, 191 and 192 on 2026-12-10; the 12-10 retrospective said this landed here, and on 2026-12-12 it had not).

## Rollback

| Owner       | How                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| ----------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| uv tool     | `toolchain plan rollback <receipt>` reinstalls the saved requirements, constraints and overrides with the saved `python` and options and verifies the receipt and `uv pip freeze` byte-identical. By hand: `uv tool install --force` with the requirements, constraints and overrides in the saved receipt, its `python`, and a flag for each `[tool.options]` key (`index` → `--default-index`, `link-mode` → `--link-mode`, `no-build` → `--no-build`, `exclude-newer` → `--exclude-newer`); a key left out drops from the new receipt. Compare the new receipt and `uv pip freeze` with the saved ones |
| npm global  | `toolchain plan rollback <receipt>` installs `<name>@<previous version>` with the mise-pinned npm. By hand: `"$(mise which npm)" install -g <name>@<previous version>`                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| pnpm global | `toolchain plan rollback <receipt>` runs `pnpm --dir <work> add -g paperclipai@<previous version>`, restarts the LaunchAgent when it is enabled and names the backup file the upgrade printed; restore that backup by hand if migrations ran, knowing it discards data written since. By hand: `pnpm add -g paperclipai@<previous version>`, then the backup restore                                                                                                                                                                                                                                      |
| Go tool     | `toolchain plan rollback <receipt>` runs `go install <name>@<previous version>` and verifies the version the binary records. By hand: `go install <name>@<previous version>`                                                                                                                                                                                                                                                                                                                                                                                                                              |
| mise global | `toolchain plan rollback <receipt>` runs `mise use -g <tool>@<saved request>` and checks `~/.config/mise/config.toml` byte for byte when the saved request was exact. By hand: `mise use -g <tool>@<previous version>`; it rewrites the request in `~/.config/mise/config.toml`, so undo it with `mise use -g <tool>@<request saved before>` (for example `latest`)                                                                                                                                                                                                                                       |
| Homebrew    | `toolchain plan rollback <receipt>` runs `brew uninstall --ignore-dependencies --formula <name>` then `brew link <name>` while the replaced keg stays in the Cellar; the plan refuses naming the keg when it is gone. Without the old keg, fetch the previous bottle from ghcr by the sha256 in the homebrew-core history (not rehearsed). A cask rollback is not offered: Homebrew keeps no previous copy of the app bundle                                                                                                                                                                              |
| App Store   | None: the App Store keeps no previous version. `toolchain plan rollback` refuses a receipt holding an App Store app, and a failed action's report says no rollback is offered                                                                                                                                                                                                                                                                                                                                                                                                                             |

## Not verified

- The pnpm global, Go tool and App Store app plan, apply and rollback through `toolchain` on this host (covered by tests with fake runners only), restoring a Paperclip database backup, a Homebrew rollback through `toolchain plan rollback` on this host (the 2026-12-20 rehearsal ran the native commands by hand), and a Homebrew rollback without the old keg kept. No Go tool has had a newer release. Verified: App Store upgrade (2026-12-23, WPS Office 12.1.30313 -> 12.1.30324, with no password asked on the terminal; whether macOS showed a dialog was not observed); Homebrew formula (2026-12-20, `libngtcp2` 1.26.0 -> 1.27.0 -> 1.26.0 with the old keg kept: `brew list --versions libngtcp2` reads `libngtcp2 1.26.0` and `/opt/homebrew/opt/libngtcp2` points to the 1.26.0 keg); npm global (2026-12-18, context-mode 2.2.21 -> 2.2.20 -> 2.2.21); mise global (2026-12-19, architecture-publisher 0.30.0 -> 0.29.0 -> `latest` 0.30.0, `config.toml` byte-identical afterwards); uv tool (2026-12-19, cli-anything-hub 0.4.1 -> 0.4.0 -> 0.4.1 from the saved receipt: `uv pip freeze` identical, and the receipt byte-identical only once `--default-index` and `--link-mode` were passed for its two `[tool.options]` keys).
- A pass under a mise `minimum_release_age` other than `"0h"`.
- A rebuild of the host from the exported Brewfiles and the receipts.
