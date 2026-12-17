# Host software inventory

This is the declared software on this host, so that new or unexplained software can be spotted.
[tools.toml](tools.toml) is the single source of truth for the declarations of every channel: Homebrew taps, formulae and casks, Mac App Store apps, Go tools, npm globals, uv tools, pnpm globals and mise global tools.
[Brewfile](Brewfile) and [Brewfile.uv](Brewfile.uv) are generated from it by `python3.14 -I libexec/tools-manifest.py generate`, and `python3.14 -I libexec/tools-manifest.py reconcile` compares it with the live host, read-only: declared but not installed, installed but not declared (for formulae, only those installed on request), and declared entries that differ (uv main requirement, extras, `with:` requirements and source path; mise versions and requested versions).
This file keeps what the manifest cannot hold: the MCP servers each agent product starts, and the measured notes below.
Nothing here installs, upgrades or removes software; each channel keeps its own owner.

Measured on **2026-11-16**; versions updated on 2026-11-18 after the host upgrade to the latest stable releases, and again on 2026-12-12 and on 2026-12-17 from the live host (`uv tool list --show-version-specifiers`, `npm ls -g`, `pnpm ls -g`, `mise ls --global`).
Re-measure before relying on a figure, and use [How to check for drift](#how-to-check-for-drift) to compare the live host with these files.

## Summary

Every channel's declarations live in [tools.toml](tools.toml); [Brewfile](Brewfile) and [Brewfile.uv](Brewfile.uv) are generated from it.
`python3.14 -I libexec/tools-manifest.py reconcile` prints each channel's declared and installed counts and every difference; it reads the live host and changes nothing.

| Channel                  | Declared in                             | Read live with                                                   |
| ------------------------ | --------------------------------------- | ---------------------------------------------------------------- |
| Homebrew taps            | tools.toml (generated into Brewfile)    | `brew tap`                                                       |
| Homebrew formulae        | tools.toml (generated into Brewfile)    | `brew info --json=v2 --installed` (`installed_on_request`)       |
| Homebrew casks           | tools.toml (generated into Brewfile)    | `brew list --cask`                                               |
| Mac App Store apps       | tools.toml (generated into Brewfile)    | `mas list`                                                       |
| Go tools                 | tools.toml (generated into Brewfile)    | `go env GOBIN GOPATH`, then the bin directory                    |
| uv tools                 | tools.toml (generated into Brewfile.uv) | `uv tool list --show-version-specifiers` and each tool's receipt |
| npm globals              | tools.toml (generated into Brewfile)    | `npm ls -g --depth=0 --json` with mise's npm                     |
| pnpm globals             | tools.toml                              | `pnpm ls -g --depth=0 --json`                                    |
| mise global tools        | tools.toml                              | `mise ls --global --json`                                        |
| MCP servers, per product | Each product's configuration file       | see below                                                        |

On 2026-12-17 `brew bundle check --file=Brewfile --no-upgrade` reports `The Brewfile's dependencies are satisfied.`, and `brew bundle cleanup --file=Brewfile` lists no undeclared software, only Homebrew cache files it would remove.
At 16:39 the same day `reconcile` reported software installed after 15:46 that `tools.toml` did not declare: the casks `open-design`, `open-island`, `open-science`, `open-video-downloader`, `open-webui`, `openchamber`, `opencode-desktop`, `opencodex`, `opendisk`, `openframeworks`, `openhuman` and `openworker`, and the leaves `languagetool-rust`, `openapi`, `openapi-diff`, `openapi-generator`, `openapi-tui`, `openjdk@25`, `rust-analyzer`, `rust-parallel`, `rust-script` and `rust-wasm`. On the owner's decision at 17:09 those 22 items were added to `tools.toml`, and `reconcile` then reports all nine channels consistent. `brew bundle dump` also printed `brew "rust"` (installed on request, 1.100.1, a dependency of `rust-script` and `rust-wasm`), which `reconcile` did not report because it is not a leaf; later the same day the owner said 「写进」 and it was added to `tools.toml` as well. Also on 2026-12-17 the 工具供应链 session installed `whisper.cpp` 1.9.6 on the HyperFrames session's request (for its whisper-cpp transcription engine), and it was added to `tools.toml` in dump order.
A fresh `brew bundle dump --file=- --no-uv` differs from the Brewfile only in the generated comments (header, descriptions, the uv note) and the position of `hermes-desktop`; the uv lines live in [Brewfile.uv](Brewfile.uv).

## Homebrew

[Brewfile](Brewfile) is generated from [tools.toml](tools.toml) by `libexec/tools-manifest.py generate`.
Its order, descriptions and tap trust follow `brew bundle dump` under the installed Homebrew (`brew --version`).
Tap trust is recorded per entry in tools.toml: `trusted = true` on a tap trusts the whole tap, and `trusted = true` on a formula or cask trusts that entry alone.
The Brewfile records names, not versions; `brew list --versions` gives the installed versions.

## uv tools

uv (Homebrew; `uv --version` gives the installed version).
[tools.toml](tools.toml) declares the uv tools with `spec` (the pin, rendered as `name[extras]==version`), `path` (a wheel or directory to install from) and `with:` requirements; [Brewfile.uv](Brewfile.uv) is generated from it.
`uv tool list --show-version-specifiers` gives each installed version and the requirement uv recorded in its receipt; `uv tool list --outdated` gives upgrade candidates (see `libexec/supply-census.py`).
An entry without `spec` or `path` has no version requirement, so a reinstall takes the latest release; `tools.toml` is the list.
Each receipt also records uv's options (such as `exclude-newer-span` or a fixed `exclude-newer`); read them from the tool's `uv-receipt.toml` under `uv tool dir`.

`agent-reach` is installed from local files, not from an index.
Its three wheels live in this repository under `vendor/agent-reach161/`: `agent_reach-1.6.1-py3-none-any.whl`, `feedparser-6.0.14-py3-none-any.whl` and `feedparser_sgmllib-2.1.0-py3-none-any.whl`.
[tools.toml](tools.toml) gives the main wheel as `path` and the two extra wheels as `with:` requirements, all relative to the repository; `generate` writes them into [Brewfile.uv](Brewfile.uv) relative to that file's own directory (`__dir__`), resolved when `brew bundle` reads it, in the PEP 508 form uv accepts.
`brew bundle check --file=Brewfile.uv` does not recognise pinned (`==version`) or local-path lines and reports them as missing; compare uv tools with `reconcile` instead.
`vendor/` is tracked in git and keeps the wheels independent of other checkouts' `build/` folders.
`symphron` is installed from the `~/projects/symphron` checkout declared as `path`; a reinstall reads that directory.

## npm globals

The `npm` on `PATH` is mise's npm (`npm --version` gives it).
Its global prefix is `/opt/homebrew`, so global packages live in `/opt/homebrew/lib/node_modules`, the same tree as Homebrew's `node` (`node --version`).

[tools.toml](tools.toml) declares the npm packages other than `npm` itself; `npm ls -g --depth=0 --json` lists those plus `npm`, the copy bundled with Homebrew's `node`.
`npm` itself is not declared (D-92), and `reconcile` leaves it out of the comparison for the same reason.

## pnpm globals

pnpm (Homebrew; `pnpm --version` gives the installed version); global directory `~/Library/pnpm/global/v11`.
[tools.toml](tools.toml) declares `paperclipai`; `pnpm ls -g --depth=0 --json` gives the installed version.

Paperclip's LaunchAgent `ing.paperclip.paperclipai` was re-enabled on 2026-12-04 17:06 (D-130); it runs on port 3100 and `/api/health` answers. It was disabled and unloaded from 2026-11-18 18:02:21 to 2026-12-04 17:03.

## mise global tools

mise (Homebrew; `mise --version` gives the installed version); global configuration `~/.config/mise/config.toml`.
[tools.toml](tools.toml) declares the global tools with the versions they request; `mise ls --global --json` gives the installed versions.

Other installed mise versions belong to repositories and are declared in their own `mise.toml` and lockfiles.

## MCP servers

Stale since 2026-11-18 17:45 for launchers: another session's workstation review changed Codex's and Claude's MCP servers, hooks and plugins that day (listed in the status section of [supply-chain.md](supply-chain.md)). The server names and counts were re-measured on 2026-12-17; re-measure a row's launcher before relying on it.

Names and launchers only.
Paths are shortened to `~`; credentials, environment values and URL query strings are left out.
"Bridge" means `/usr/bin/env -i HOME=… PATH=… /opt/homebrew/bin/mcporter --config ~/.mcporter/mcporter.json serve --servers <name> --stdio`, which starts the server of the same name in [mcporter](#mcporter).

### Claude Code

| Server     | Where declared                | Launcher                                                               |
| ---------- | ----------------------------- | ---------------------------------------------------------------------- |
| hindsight  | `~/.claude.json`, user scope  | `/opt/homebrew/bin/node ~/.hindsight/coding-agents/dist/mcp-server.js` |
| notion     | `~/.claude.json`, user scope  | HTTP, `https://mcp.notion.com/mcp`                                     |
| openaiDocs | `~/.claude.json`, user scope  | Bridge to `openaiDeveloperDocs` (renamed 2026-11-20, owner's word)     |
| semantica  | `~/.claude.json`, user scope  | Bridge                                                                 |
| semble     | `~/.claude.json`, user scope  | `~/.local/bin/semble` (uv tool)                                        |
| repowise   | `~/.claude.json`, project `~` | HTTP, `https://api.repowise.dev/mcp/hengyangds/ethos`                  |
| serena     | `~/.claude.json`, user scope  | `~/.local/bin/serena start-mcp-server` (uv tool `serena-agent`)        |

### Codex

Declared in `~/.codex/config.toml`.

| Server                   | Launcher                                                                                        |
| ------------------------ | ----------------------------------------------------------------------------------------------- |
| codebase-memory          | `/opt/homebrew/bin/node /opt/homebrew/lib/node_modules/codebase-memory-mcp/bin.js` (npm global) |
| context7                 | `/opt/homebrew/bin/context7-mcp` (Homebrew formula)                                             |
| openaiDeveloperDocs      | Bridge                                                                                          |
| repowise-hermes-readonly | Bridge                                                                                          |
| serena                   | `~/.local/bin/serena start-mcp-server --context codex …` (uv tool `serena-agent`)               |
| semble                   | `~/.local/bin/semble` (uv tool)                                                                 |
| context-mode             | `/opt/homebrew/bin/node /opt/homebrew/lib/node_modules/context-mode/server.mjs` (npm global)    |
| hindsight                | `/opt/homebrew/bin/node ~/.hindsight/coding-agents/dist/mcp-server.js`                          |
| notion                   | HTTP, `https://mcp.notion.com/mcp`                                                              |
| semantica                | Bridge                                                                                          |
| node_repl                | `/Applications/ChatGPT.app/Contents/Resources/cua_node/bin/node_repl` (inside the ChatGPT app)  |
| playwright               | `/opt/homebrew/bin/playwright-mcp --headless` (Homebrew formula)                                |
| pycharm                  | HTTP, `http://127.0.0.1:64462/stream` (loopback)                                                |
| rea                      | Disabled; `/opt/homebrew/bin/rea mcp` (npm global `rea-agents`)                                 |

### Hermes

Declared in `~/.hermes/config.yaml`.

| Server                   | Launcher                                                                                                                             |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------ |
| browser_use              | `~/.local/bin/browser-use --mcp` (uv tool)                                                                                           |
| semantica                | Bridge                                                                                                                               |
| hindsight                | The `hindsight-embed` tool's Python runs `dotenv -f ~/.hindsight/profiles/coding-agent.env run` around mcporter's `hindsight` server |
| repowise-hermes-readonly | `/opt/homebrew/bin/mcporter --config ~/.mcporter/mcporter.json --root ~/.mcporter serve --servers repowise-hermes-readonly --stdio`  |
| cloudflare               | HTTP, `https://mcp.cloudflare.com/mcp`; credential in the configuration                                                              |
| context7                 | HTTP, `https://mcp.context7.com/mcp`                                                                                                 |
| fireflies                | HTTP, `https://api.fireflies.ai/mcp`; credential in the configuration                                                                |
| gitlab                   | HTTP, `https://gitlab.com/api/v4/mcp`; credential in the configuration                                                               |
| semgrep                  | HTTP, `https://mcp.semgrep.ai/mcp`; credential in the configuration                                                                  |
| todoist                  | HTTP, `https://ai.todoist.net/mcp`; credential in the configuration                                                                  |
| notion                   | HTTP, `https://mcp.notion.com/mcp`; auth oauth, enabled                                                                              |

### mcporter

Declared in `~/.mcporter/mcporter.json`; reached through the bridges above.

| Server                   | Launcher                                                                                                                     |
| ------------------------ | ---------------------------------------------------------------------------------------------------------------------------- |
| exa                      | HTTP, `https://mcp.exa.ai/mcp`; credential in the configuration                                                              |
| hindsight                | HTTP, `http://127.0.0.1:9077/mcp` (loopback)                                                                                 |
| openaiDeveloperDocs      | HTTP, `https://developers.openai.com/mcp`                                                                                    |
| repowise-hermes-readonly | `/opt/homebrew/bin/docker run --network none --cap-drop ALL …` on image `sha256:3c01d3ef3a7c…` (by digest), read-only mounts |
| semantica                | `~/.local/bin/semantica-mcp` (uv tool `semantica`)                                                                           |
| tavily                   | HTTP, `https://mcp.tavily.com/mcp/`; credential in the configuration                                                         |

### What the MCP list shows

- Claude and Codex both run serena from the uv tool `serena-agent`, pinned to the version declared in [tools.toml](tools.toml).
  Until 11-16, Claude's serena came from the plugin `serena@claude-plugins-official`, which runs `uvx --from git+https://github.com/oraios/serena` and so took an unreleased build from the default branch (2.1.1.dev0 at commit `0cef825f` on 11-16).
  That plugin contains nothing but this server; it is now disabled, and its args (`start-mcp-server`, the default `desktop-app` context) are kept in the user-scope entry.
  Pinning the marketplace by commit would not have pinned the server, because the plugin names no tag or commit.
  Sessions started before the change keep the plugin's server until they restart.
  To undo: `claude mcp remove serena --scope user`, then `claude plugin enable serena@claude-plugins-official --scope user`.
- Hindsight's server and hooks for Claude and Codex run `/opt/homebrew/bin/node`, Homebrew's link to its current `node`.
  Until 11-16 all eight launches called `node` by name and ran whichever `node` came first on `PATH`: the server entry in `~/.claude.json` and `~/.codex/config.toml`, and three hooks each (session start, prompt, stop) in `~/.claude/settings.json` and `~/.codex/hooks.json`.
  The hindsight-coding-agents installer writes `node` by name, so re-running it, for example to stage 0.8.7 over the staged 0.8.6, puts the name back; check these eight lines afterwards.
  Its auto-update does not do this here: it only updates a runtime staged through `npx`, and this one was staged from the npm global tree. 0.8.7 has no setting for the interpreter path.
  Upstream [vectorize-io/hindsight#6557](https://github.com/vectorize-io/hindsight/issues/6557) tracks the bare `node` in the jobs the hooks start; [a comment on 11-16](https://github.com/vectorize-io/hindsight/issues/6557#issuecomment-6920872176) adds the installer side and asks it to keep a pinned interpreter or accept one explicitly, not to use `process.execPath`, which resolves to a versioned Homebrew path.
  Codex was restarted at 20:14 on 11-16: `config.toml` and `hooks.json` kept the absolute path, and the new Codex hindsight server ran on `/opt/homebrew/bin/node`.
  Codex then skipped the three changed hooks without an error, because it runs a hook from `hooks.json` only while the hook's content matches the `trusted_hash` saved under `[hooks.state]` in `config.toml`.
  The owner trusted the changed hooks in Codex at 20:32. A Codex session at 20:33, run with a `NODE_OPTIONS` probe and without `--dangerously-bypass-hook-trust`, started all three on `/opt/homebrew/bin/node`, and Hindsight logged `session_start`, `inject_recall` and `retain_ok`.
  Any later change to a Codex hook's command, including a re-run of the installer, needs the same trust review before Codex runs it again.
- Codex's `codebase-memory` server also runs `/opt/homebrew/bin/node`, on the package's `bin.js` wrapper, which starts the package's native `bin/codebase-memory-mcp`.
  Until 11-16 it started `/opt/homebrew/bin/codebase-memory-mcp`, a link to `bin.js`, whose `#!/usr/bin/env node` line took `node` from `PATH`.
  The change was made with Codex stopped and checked after reopening it; to undo, set the entry back to `command = "/opt/homebrew/bin/codebase-memory-mcp"` with no `args`.
- oh-my-codex's hooks come only from its Codex plugin, which covers all eight hook events with `node` on the plugin's `codex-native-hook.mjs`.
  Until 11-16, `~/.codex/hooks.json` also held eight fallback groups that `omx setup` had written with the resolved `process.execPath`, `/opt/homebrew/Cellar/node/26.13.0/bin/node`.
  That keg was gone after Homebrew moved `node` to 26.13.1_2, so each of these hooks exited 127 at every session start, prompt and stop, and by configuration also at every tool call and compaction.
  They were removed on 11-16; the previous file is `~/.codex/hooks.json.pre-omx-fallback-removal-20261116`, and copying it back undoes the change.
  The removal moved the Stop hook `codex-reply-inbox-hook.py` from position 4 to 3, so the owner trusted it again in Codex; a Codex session at 20:48 then ran every hook with exit 0.
  `omx setup` and `omx update` write the fallback again with the then-current Cellar path, and oh-my-codex's `config/generator.js` writes `trusted_hash` entries for its own hooks into `config.toml`, so those hooks skip Codex's trust review.
- The superpowers plugin gives Codex no hooks by design: since v6.1.1 its Codex manifest declares `hooks: {}`, and its release notes say Codex triggers the skills on its own.
  The trust entry `superpowers@superpowers-marketplace:hooks/hooks.json:session_start:0:0` (`sha256:62acbaff…`) was left from an earlier version and was removed from `config.toml` on 11-16 while Codex was running; Codex still read the file afterwards.
  It stayed gone after Codex was quit and reopened at 21:11, including Codex's own rewrite of `config.toml` at startup.
- Codex does not show asynchronous hooks: `codex exec` prints `hook: <event>` lines only for hooks that run synchronously and are not built in (`should_emit_hook_notification` in `codex-rs/core/src/hook_runtime.rs`, the same in `rust-v0.169.0`).
  The Stop hook `codex-reply-inbox-hook.py` is the only one with `"async": true` in `~/.codex/hooks.json`, so a Stop event lists one hook fewer than it runs; on 11-16 a shell probe recorded it running with exit 0.
  It runs in the background, so its failures never appear as `Failed`; its output in `~/.local/state/agent-channel/codex-replies/` is the only sign that it worked.
  When a Codex session shuts down, `abort_all()` cancels async hooks still running, and their process group is killed with SIGKILL: each hook starts in its own session and process group (`ProcessMode::NewSession`), and a `ProcessTreeGuard` in `codex-rs/hooks/src/engine/command_runner.rs` kills that group unless the hook already finished; a timeout ends it the same way.
  A hook outlives Codex only if Codex itself is killed or crashes, since macOS has no parent-death signal and the hook `timeout` is enforced by Codex, or if a descendant left the group.
  The reply-inbox hook starts no other process. It writes the whole reply to `.<marker>.<pid>.partial`, hard-links that to `<marker>.md` and then removes the `.partial`, so a kill in that window leaves the `.partial` behind but never a half-written `.md`.
  A test on 11-17 with a scratch `CODEX_REPLY_INBOX` and a SIGKILL injected around `os.link` showed both outcomes: killed before the link, only the complete `.partial` remained and no `.md` was delivered; killed after it, the `.md` and the `.partial` were two links to the same file.
  A reply missing from the inbox is still in the Codex thread, where the codex-thread-messaging reader finds it. A `.partial` whose process is gone can be deleted; on 11-17 the real inbox held 264 files and no `.partial`.
  This is from reading the `rust-v0.169.0` source; the local app runs 0.169.0-alpha.11.1, and no interruption was staged to watch it happen.
- Remote endpoints that receive agent context: cloudflare, context7, exa, fireflies, gitlab, notion, openaiDeveloperDocs, repowise, semgrep, tavily and todoist.

### Restarting Codex

After a restart the Codex app started its MCP servers with the changed commands; whether a new thread in an app that is still running picks up a change was not tested. `codex exec` reads `config.toml` and `hooks.json` afresh for each run.
Restarting means quitting ChatGPT.app (bundle `com.openai.codex`), whose Codex app-server and MCP servers exit with it.
On 11-16 it was restarted at 20:14, 20:17 and 21:11; each time Codex rewrote `config.toml` at startup and kept the edits made before.

A restart cuts off any turn in progress.
At 21:10:56 a long-running thread logged `turn_aborted` (`interrupted`) after a 47-minute turn, and Codex's goals feature (`features.goals = true`) started a new turn on its own at 21:12.
A process that turn had started, a 90-minute repowise test run, kept running, but its launcher died with the app-server, so the result file it would have written never appeared and only the log remained.

Before restarting, check for recent thread activity:

```bash
sqlite3 -readonly ~/.codex/state_5.sqlite "SELECT substr(id,1,8), datetime(updated_at,'unixepoch','localtime'), substr(title,1,40) FROM threads WHERE updated_at > strftime('%s','now','-10 minutes');"
```

## How to check for drift

Run these from any directory; they only read.

Compare the declared state with the live host across every channel in tools.toml:

```bash
python3.14 -I "$HOME/projects/toolchain-management/libexec/tools-manifest.py" reconcile
```

It reports declared but not installed, installed but not declared, and declared entries that differ per channel, and exits 1 when anything differs; add `--json` for JSON, or `--channel uv` (repeatable) to read one channel.
After editing tools.toml, regenerate the two generated files and check them:

```bash
python3.14 -I "$HOME/projects/toolchain-management/libexec/tools-manifest.py" generate
```

Declared Homebrew software that is missing:

```bash
brew bundle check --file="$HOME/projects/toolchain-management/Brewfile" --no-upgrade --verbose
```

It prints `The Brewfile's dependencies are satisfied.` when everything declared is installed.
Anything it lists was removed or renamed since the Brewfile was written.

Installed Homebrew software that is not declared:

```bash
brew bundle cleanup --file="$HOME/projects/toolchain-management/Brewfile" </dev/null
```

It exits 0 when nothing undeclared is installed; it may still suggest `--force` because old downloads could be cleaned, and that suggestion can be ignored.
Otherwise it lists `Would uninstall …` and `Would untap …` entries and exits 1; those are new or unexplained software.
Keep stdin closed: in a terminal, Homebrew 7 asks whether to proceed, and a yes runs the cleanup.
Never add `--force`: it uninstalls the listed software and resets Homebrew's tap trust store to the Brewfile's trust entries.

Every difference, including tap trust and descriptions:

```bash
brew bundle dump --file=- --no-uv | diff "$HOME/projects/toolchain-management/Brewfile" -
```

The other channels, to compare with tools.toml:

```bash
uv tool list --show-version-specifiers
```

```bash
"$(mise which npm)" ls -g --depth=0
```

```bash
pnpm ls -g --depth=0
```

```bash
mise ls --global
```

The MCP server names, without values:

```bash
jq -r '.mcpServers | keys[]' ~/.claude.json
```

```bash
jq -r '.projects | to_entries[] | select((.value.mcpServers // {}) | length > 0) | "\(.key): \(.value.mcpServers | keys | join(" "))"' ~/.claude.json
```

```bash
find ~/.claude/plugins/cache -name .mcp.json -exec jq -r 'keys[]' {} +
```

```bash
grep -E '^\[mcp_servers\.[^].]+\]$' ~/.codex/config.toml
```

```bash
yq '.mcp_servers | keys' ~/.hermes/config.yaml
```

```bash
jq -r '.mcpServers | keys[]' ~/.mcporter/mcporter.json
```

What a difference means:

| Difference                                                           | Meaning and next step                                                                                                                                              |
| -------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `brew bundle check` lists an entry                                   | Declared software was removed or renamed. Find out which session removed it, then reinstall it through its owner or record the removal.                            |
| `brew bundle cleanup` lists an entry                                 | Software arrived without being declared. Find its installer (an agent session, a dependency, a self-updating app), then declare it or remove it through its owner. |
| A newer version in a list                                            | Expected after an upgrade. Confirm it came from the channel's owner or a supply lane before updating tools.toml.                                                   |
| A new package, tool or MCP server, or a changed launcher or endpoint | Treat it as unexplained until a session or the user accounts for it.                                                                                               |

After an accepted change, edit tools.toml, run `python3.14 -I libexec/tools-manifest.py generate`, and commit tools.toml with the regenerated Brewfile and Brewfile.uv, with the date and the reason.
