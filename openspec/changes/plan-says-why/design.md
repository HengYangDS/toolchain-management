## Context

`plan.build` takes the reasons out of the observations before it computes the digest, and
`plan.report` prints them as `held <key>: <reason>`. Only the uv planner writes any.

The `app-running` gate runs `pgrep -f` with the bundle's `Contents/` path. DR-0005 accepted that this
also matches a shell or an editor whose arguments name the path.

## Goals / Non-Goals

- Goal: every target the owner names is answered in the report, by an action or by a reason.
- Goal: the gate refuses while a process runs from the bundle, whoever owns the process.
- Non-goal: a reason for each item of a plan without named targets. The census lists those.

## Decisions

- Add the missing reasons once, in `plan.build`, by comparing the request's targets with the actions
  and the reasons already given. Each planner would otherwise need the same branch. A uv target is
  compared by its normalized name, because its action carries the installed spelling.
- The reason says that the channel lists no newer version. For uv, npm and mise it adds that they
  hide any version inside the release age, and for a cask that Homebrew may leave out an app that
  updates itself. The planner does not query a registry again to find which case applies; for
  Homebrew, uv and npm the census lists a version that is too young.
- Anchor the existing `pgrep -f` pattern, so that the bundle's path must be the program or, after any
  options, the script it was started with. `pgrep -a` keeps the ancestors of the command, which
  `pgrep` leaves out by default.
- Add the `lsof` probe that the `in-use` gate already uses. It finds a program of the bundle that was
  started under a bare name.
- Reading `ps -axo pid=,comm=` instead was tried first and rejected. `comm` is the name a process was
  started with and not its executable, `ps` escapes a name such as `文心` when the locale is not
  UTF-8, and a script run by a shell shows only the shell.

## Risks / Trade-offs

- A process of another user that was started under a bare name is not seen, because `lsof` does not
  list it without root. Its app's other processes are.
- An editor or a shell command whose first argument is a file in the bundle still refuses the batch.
  This errs on the safe side, and the refusal names the pid.

## Review

One reviewer who had not seen the Change read commit `29881cd` on 2026-12-24 and reported eight
findings. That version read `ps`, and the review showed that it missed running apps the old probe
found; the decisions above replaced it. The reason claimed for every channel what holds for three;
it now differs by channel, and a named item that is not installed is refused. The tests now apply
the pattern to command lines, cover several bundles and actions, and check that the reasons are
outside the digest. A docstring that contradicted the guide was corrected.
