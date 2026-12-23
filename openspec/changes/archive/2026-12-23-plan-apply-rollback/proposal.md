## Why

Phase 1 gave the host one command that reads its software; every change to that software is
still a session typing package-manager commands by hand, and the rules that guard a change (the
release age, holds, who may apply, a running host-admission ticket) live in prose. The approved
product design's second phase gives the product the ability to plan a change, let the owner say
yes to exactly what was shown, apply it under those rules, verify each step and leave a receipt
that a rollback can replay.

## What Changes

- **BREAKING** `toolchain` gains two verbs, `plan` and `apply`, and is no longer read-only. The
  read-only verbs are unchanged. `plan upgrade [channel:name ...] [--package NAME]...` and `plan
rollback <receipt>` change nothing on the host; `apply <plan> --expect-digest D --actor A [--ack
GATE]... [--owner-words TEXT]` changes host software only for a plan whose digest still matches
  a fresh observation, after every gate passes, and when the caller names the digest the owner
  was shown.
- **BREAKING** The catalog's `policy.toml` accepts `[age].advisories`, `[execution].state_dir`,
  a required `[preflight]` table and `[[checks]]` tables, and `tools.toml` accepts `owner_exempt`
  on uv and mise entries, `moves_with` on uv entries, `follows` and `allow_scripts` on npm
  entries. `catalog/policy.toml` in this repository declares them for this host.
- Phase 2 covers three channels: uv, npm and mise. Homebrew formulae and casks, pnpm, mas, Go
  tools, install and uninstall, and `service` restarts stay out of scope until phase 3.

## Capabilities

### New Capabilities

- `plan-and-apply`: planning upgrades and rollbacks for uv, npm and mise, the digest binding the
  owner's yes, the gates before the first action, receipts and the before state, per-action
  verification, post-batch checks, the catalog follow-up, and the rule that apply never rolls
  back by itself.

### Modified Capabilities

- `toolchain-command`: the command's verb list and its exit codes and output contract now cover
  `plan` and `apply`.
- `host-catalog`: the catalog schema gains the entries and policy tables plan, apply, its gates
  and its checks read.

## Impact

- Host state: plans and receipts live under `execution.state_dir`
  (`~/.local/state/toolchain-management` on this host), which is added to the host's backup
  sources separately.
- Host software: the product can now change uv tools, npm globals and mise global tools only
  through the explicit plan-and-yes path; the default verbs still change nothing.
- No new dependency; the package stays standard-library only.
