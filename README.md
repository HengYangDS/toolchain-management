# toolchain-management

This host's user-level software, declared once and compared with what is installed. The repository
holds the declaration, the `toolchain` command that reads it against the host, and the decisions
behind both. In this phase the command only reads; it changes no software.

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
```

- `status` shows the catalog's counts, which channels differ from the host, and the owners of
  everything else.
- `reconcile` lists, per channel, what is declared but not installed, installed but not
  declared, and declared but different.
- `census` lists newer versions with their age against the declared release age and the reasons
  they are held.
- `export` prints a Brewfile for `brew bundle`, with local wheels as absolute file URLs.

`--json` gives JSON. Exit 0: nothing to report. Exit 1: the host differs or a channel could not be
read. Exit 2: a usage error or a catalog that cannot be loaded. The command finds the catalog from
`--catalog`, else from `catalog = "<dir>"` in `~/.config/toolchain-management/config.toml`.

The command is installed as a uv tool from this checkout, and declared in the catalog like any
other. Setting up a checkout and running the checks: [CONTRIBUTING.md](CONTRIBUTING.md).
