## Context

npm versions are semantic versions, PyPI versions follow PEP 440, and mise and Go use their own forms.
The project has no version library among its dependencies.

## Goals / Non-Goals

- Goal: an upgrade plan never installs an older release than the installed one.
- Non-goal: a full version order. Rollback plans still install older versions; that is their purpose.
- Non-goal: Homebrew and the App Store. Both name only items they would upgrade themselves.

## Decisions

- Compare only the release numbers, and a PEP 440 post-release number. Versions that differ only in a
  pre-release or build part, or that do not start with a number, are not called older, so the channel's
  own judgement stands for them. A wrong "older" would hold a tool for good; this rule can only miss
  one.
- Drop the reading of the installed version's upload time. It stood in for this comparison, and it held
  a tool for good when the release was gone from PyPI.
- Filter in `npm.outdated`, which the census and the planner share.
- A dependency such as `packaging` was rejected: it knows PEP 440 only.

## Risks / Trade-offs

- A move from a release to a pre-release of the same number is not recognised as a step back.
