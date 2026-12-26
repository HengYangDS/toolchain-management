## Context

`mise ls --global --json` reports the tool entries the merged configuration gives each name. When
the current directory's own mise config pins a tool that the global config also names, mise shows
the project's entry and the global row disappears from `--global`. Observed on 2026-12-26 after
`mise use -g github:HengYangDS/ethos@0.3.0-beta.1`: from `/tmp` the listing held three tools; from
`~/projects/toolchain-management` it held two; `mise -C / ls --global --json` from that directory
held three.

## Goals / Non-Goals

- Goal: the mise channel's global listing and plan rows do not depend on the caller's directory.
- Non-goal: changing mise's behaviour or how project pins shadow global ones for project commands.

## Decisions

- Run the listing as `mise -C / ls --global --json`. The root directory holds no mise config, while
  the home directory can hold `~/mise.toml`, `~/mise.local.toml` or `~/.tool-versions`, which
  would shadow a global tool again. One helper, `global_rows(run)`, serves `reconcile` and `rows`.
- `mise latest`, `mise settings get` and `mise use --global` are left as they are. `mise settings
get` was tested in a temporary directory whose `mise.toml` set `minimum_release_age` and
  `minimum_release_age_excludes`: the directory and `/tmp` gave the same answers, so it does not
  follow the directory.

## Risks / Trade-offs

- A mise config in the root directory would still be merged; no regular host has one, and `-C /`
  gave three tools on this host on 2026-12-26.

## Review

One reviewer who had not seen the Change read commit 0777436 on 2026-12-26 and reported four low
findings. The listing now runs from `/` instead of the home directory, the fake runner keys for
`ls` and `config` are no longer prefixes of each other, the apply test dispatches by the full
command prefix, the settings reasoning cites the test, and the tasks are ticked.
