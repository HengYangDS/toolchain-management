---
subject: toolchain-management:docs:decisions
role: index
state: canonical
relations:
  part_of: ../README.md
---

# Decision Records

Purpose: list the decision records of toolchain-management by number, with the status of each and
the day it was decided.

See also: the Docs Registry contract that `ethos status --json` names among the documentation
sources; it fixes this page's form and the metadata, body and marks of each record.

| Record                                                                                                     | Status   | Date       |
| ---------------------------------------------------------------------------------------------------------- | -------- | ---------- |
| [DR-0001: One declaration, native channels, a read-only reconcile](dr-0001-one-declaration.md)             | Accepted | 2026-12-17 |
| [DR-0002: Nix is deferred](dr-0002-nix-deferred.md)                                                        | Accepted | 2026-12-17 |
| [DR-0003: A governed product that changes software only after a yes](dr-0003-governed-product.md)          | Accepted | 2026-12-19 |
| [DR-0004: Plan, apply and rollback for uv, npm and mise](dr-0004-plan-and-apply.md)                        | Accepted | 2026-12-19 |
| [DR-0005: Homebrew formulae and casks plan, apply and ownership discovery](dr-0005-homebrew-plan-apply.md) | Accepted | 2026-12-20 |
| [DR-0006: Homebrew formula rollback and multi-command actions](dr-0006-homebrew-formula-rollback.md)       | Accepted | 2026-12-21 |
| [DR-0007: pnpm globals and the service they run](dr-0007-pnpm-service-backup.md)                           | Accepted | 2026-12-21 |
| [DR-0008: Go tools and rollback, taps reconcile-only](dr-0008-go-tools-and-taps.md)                        | Accepted | 2026-12-21 |
| [DR-0009: App Store apps in plan and apply, no rollback](dr-0009-mas-upgrade.md)                           | Accepted | 2026-12-21 |

Accepted: in force. Superseded: a later record replaced it whole. Deprecated: no longer in force,
with no successor. Rejected: a ruling not to adopt, in force. A record that updates another
replaces or adds to a marked part of it.
