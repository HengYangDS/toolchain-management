# toolchain-management

This host's user-level software, declared once and compared with what is installed. The repository
holds the declaration, the `toolchain` command that reads it against the host, and the decisions
behind both. The read verbs change nothing; `plan` and `apply` change uv, npm, mise, pnpm global, Go tool,
App Store app and Homebrew formula and cask software only after a shown plan and an explicit
yes.

## Layout

- `catalog/`: this host. `tools.toml` declares Homebrew taps, formulae and casks, Mac App Store
  apps, Go tools, npm and pnpm globals, uv tools and mise global tools; `policy.toml` names the
  source of the release age, the actors who may act, and who owns the software not declared here;
  `vendor/` holds the local wheels a uv entry installs.
- `src/toolchain_management/`: the `toolchain` command, one module per package manager under
  `channels/`.
- `docs/`: how the product is built, how the host is upgraded, and the decisions; start at
  [docs/README.md](docs/README.md).

## The command

```bash
toolchain status
toolchain reconcile [--channel <channel>]
toolchain census [--channel homebrew|uv|npm] [--actor <actor>]
toolchain export brewfile|brewfile-uv
toolchain plan upgrade [channel:name ...] [--package <name>]... | plan rollback <receipt>
toolchain apply <plan> --expect-digest <digest> --actor <actor> [--ack <gate>]... [--owner-words "<text>"]
```

- `status` shows the catalog's counts, which channels differ from the host, the owners of
  everything else, and what nothing claims: `/Applications` apps and PATH executables outside the
  channels' prefixes, each with its resolved path. It exits 1 while anything is unclaimed or a
  claim source could not be read.
- `reconcile` lists, per channel, what is declared but not installed, installed but not
  declared, and declared but different.
- `census` lists newer versions with their age against the declared release age and the reasons
  they are held.
- `export` prints a Brewfile for `brew bundle`, with local wheels as absolute file URLs.
- `plan` observes uv, npm, mise, pnpm globals, Go tools, App Store apps and Homebrew formulae and casks and writes the
  actions, closure changes and digest of an upgrade or a rollback to
  `~/.local/state/toolchain-management/plans/`; it changes nothing. A Homebrew action is one
  formula or one cask; a formula's rollback replays its kept keg and a cask's is not offered. A
  pnpm action backs up its service's data, installs the registry's latest version, restarts its
  LaunchAgent when it is enabled and reads its health for the new version; its rollback
  reinstalls the previous version and names the backup file, which is restored by hand. A Go
  action installs the module proxy's latest version of a declared tool and its rollback
  reinstalls the previous version; a tap is not a plan target and stays reconcile-only. A mas
  action upgrades an outdated App Store app with mas while the app is not running and offers
  no rollback.
- `apply` runs a plan only when its digest still matches a fresh observation, the gates pass and
  `--expect-digest` names the plan the owner said yes to. It saves a receipt with the before
  state under `~/.local/state/toolchain-management/receipts/`, verifies each action, runs the
  declared checks and never rolls back by itself; `plan rollback <receipt>` prepares the undo.
  A formula rollback runs `brew uninstall --ignore-dependencies --formula <name>` then
  `brew link <name>` while the replaced keg stays in the Cellar; a cask rollback is not offered.
  A cask action is refused while one of its apps is running; a formula action is refused while a
  process runs from its keg; a pnpm action is refused while its package folder or shim is in use;
  a Go action is refused while a process runs from its binary; an App Store app is refused
  while the app runs.

`--json` gives JSON. Exit 0: nothing to report, or every action and check passed. Exit 1: the
host differs, a channel or claim source could not be read, discovery found something unclaimed,
or apply was refused, stale, failed or a check failed. Exit 2: a usage error, a catalog that cannot be loaded, or a plan that cannot be
resolved. The command finds the catalog from
`--catalog`, else from `catalog = "<dir>"` in `~/.config/toolchain-management/config.toml`.

The command is installed as a uv tool from this checkout, and declared in the catalog like any
other. The install is a copy of the checkout, not editable, so a Change that lands on `dev`
reaches the command on PATH only after `uv tool install --force --offline
~/projects/toolchain-management`. Setting up a checkout and running the checks:
[CONTRIBUTING.md](CONTRIBUTING.md).
