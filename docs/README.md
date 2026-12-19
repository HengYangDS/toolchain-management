---
subject: toolchain-management:docs
role: index
state: canonical
relations: {}
---

# Documentation

This repository answers one question for this host: **what software is declared, how the host
differs from it, and what may be upgraded now.** The declared facts are in `catalog/`; these pages
explain them.

| Where                                              | What it holds                                                     | Read it when                                 |
| -------------------------------------------------- | ----------------------------------------------------------------- | -------------------------------------------- |
| [architecture/product.md](architecture/product.md) | How the command is built, its phases and where an extension joins | You change the engine or plan the next phase |
| [guides/upgrade.md](guides/upgrade.md)             | How the host's software is upgraded, checked and rolled back      | Before an upgrade pass                       |
| [decisions/](decisions/README.md)                  | Why one declaration, why not Nix, why a governed product          | You want to know why it is built this way    |

Dated host readings and the records of past passes are local evidence under
`~/projects/handoffs/`, not part of this repository.
