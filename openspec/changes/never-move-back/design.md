## Context

npm versions are semantic versions, PyPI versions follow PEP 440, and mise and Go use their own forms.
The project has no version library among its dependencies.

## Goals / Non-Goals

- Goal: an upgrade plan never installs an older release than the installed one.
- Non-goal: a full version order. Rollback plans still install older versions; that is their purpose.
- Non-goal: Homebrew and the App Store, which choose the target themselves. Homebrew calls a cask
  outdated when its version differs, so a cask its tap reverted is still planned.

## Decisions

- Compare only the release numbers, and a PEP 440 post-release number. Versions that differ only in a
  pre-release or build part, that carry a PEP 440 epoch, or that do not start with a number, are not
  called older, so the channel's own judgement stands for them.
- Drop the reading of the installed version's upload time. It stood in for this comparison, and it held
  a tool for good when the release was gone from PyPI.
- Filter in `npm.outdated`, which the census and the planner share.
- A dependency such as `packaging` was rejected: it knows PEP 440 only.

## Risks / Trade-offs

- A step back between versions with the same release number is not recognised, such as rc2 to rc1 or a
  release to its own pre-release.
- A project that restarts its numbering, such as 20240115 to 1.0.0, is held. The plan then says that
  there is nothing to do, and the catalog's owner has to install the new version by hand once.
- A package inside a uv tool's environment can still move back when the installed one is younger than
  the release age. The plan lists every such move, as it did before.

## Review

One reviewer who had not seen the Change read commit `6931349` on 2026-12-23 and reported six findings:
two older scenarios the code no longer met, epochs called older, and statements in these documents and
the tests that said too much. All six are answered here.
