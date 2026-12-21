## Context

See proposal.md - Why. The failure is in `process.run`: `subprocess.Popen(..., text=True)`
decodes with the locale's UTF-8 codec and strict errors, so `communicate()` raises on the first
invalid byte. Every command the product runs goes through that one function.

## Goals / Non-Goals

- Goals: one place, `process.run`, reads any command output as text without raising; the
  product keeps each reader's own parsing.
- Non-Goals: changing gate logic, action commands or what counts as in use; changing the
  process module's timeout or process-group behaviour.

## Decisions

- Decode with `encoding="utf-8", errors="replace"` on the `Popen` call. A byte that is not part
  of a valid UTF-8 sequence becomes U+FFFD; the exit code and the rest of the output stay
  intact, so a reader that looks for paths or exit codes still finds them. Strict decoding
  cannot be kept: the product reads output from tools it does not own (lsof, brew, uv, go),
  and none of them promises UTF-8.
- Keep the change in `process.run` alone; no gate or reader gets its own decoder.

## Risks / Trade-offs

- A path containing invalid bytes is seen with U+FFFD, so an exact match on such a path would
  miss it; host paths the catalog names are valid UTF-8, and the rest of the output is
  unaffected.
- A test runs the interpreter itself with invalid bytes, as the existing process tests do; no
  package manager or network is called.

## Migration Plan

Fix `process.run`, run `mise run check`, land the Change, reinstall the `toolchain` uv tool, then
re-run the approved Homebrew plan.
