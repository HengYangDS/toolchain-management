## Context

The owner said `装` on 2026-12-26 after reading that `github:HengYangDS/ethos@0.3.0-beta.1` was
installed in mise for the release acceptance and not made global. The host now runs
`mise use -g github:HengYangDS/ethos@0.3.0-beta.1`, which wrote the global config and the global
`mise.lock`. The catalog does not name the tool, so reconcile reports it as installed and not
declared.

## Goals / Non-Goals

- Goal: the catalog records the global mise tool the host now has, at the requested version.
- Non-goal: changing the host; `mise use -g` was the change and the owner asked for it.

## Decisions

- Record the exact requested version `0.3.0-beta.1`, as the `npm` entry records `12.2.3`: the
  global config asks for that version, and reconcile compares the request with the declared
  version.
- A later ETHOS release on the global tool moves the entry through the mise plan or a catalog
  Change, as for the other declared mise tools.

## Risks / Trade-offs

- The global tool is a pre-release while 0.2.0 is the newest stable release; the owner chose to
  install it now through `装`.

## Review

No independent review is required: the Change edits one catalog line and changes no code.
