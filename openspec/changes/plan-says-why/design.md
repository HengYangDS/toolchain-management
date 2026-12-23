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
- One reason serves every channel: the channel lists no newer version and may hide one that is still
  inside the release age. The planner does not query the registry again to tell the two cases
  apart; for Homebrew, uv and npm the census already does.
- Read `ps -axo pid=,comm=` and compare the start of each path with `<bundle>/Contents/`. On this
  host it shows the full path of processes of other users too, such as the root helpers of
  Karabiner-Elements and ExpressVPN. `lsof` was rejected because it does not show those without
  root.

## Risks / Trade-offs

- An interpreter outside the bundle that runs a script inside it no longer refuses the batch. The
  old probe caught it, at the price of refusing for any process that names the path.
- `comm` is the name a process was started with. An app that starts a helper under a bare name is
  not seen by that helper; the app's own process is.
