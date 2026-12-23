## Why

On 2026-12-23 `apply` refused three confirmed plans as stale, and the owner had to confirm each of
their replacements. Comparing the saved plans shows why. Between `b3fe0f10` and `311dd640`
only the publish time of `cask:opencodex` differed: the product read the newest commit to the cask
file, which by then belonged to a later version. Between `ea47dab7` and `a703a4fa` the publish time
of `cask:skills-manager` had moved in the same way, and the unrelated `cask:antigravity` had joined
the outdated list. The same reading made versions look younger than they were.

An independent review of `uv-review-fixes`, made after that Change had landed, found three defects:

- `--package` planned a forced reinstall of the tool when neither the tool nor the package had
  anything newer past the release age. A reinstall drops local patches.
- `--package` was dropped without a word when the installed version was young or its upload time
  could not be read.
- The specification lost the rule that `apply` does not write the catalog.

It also found that a held uv tool was reported only as "Nothing to do."

## What Changes

- The digest of an upgrade plan no longer covers which other software is installed or outdated. The
  names of outdated formulae stay in a plan with a formula action, because `brew upgrade` also moves
  outdated dependents.
- A Homebrew publish time is that of the version Homebrew offers, found from the tap commit in its
  own metadata. The census uses the same reading.
- A uv plan whose compile changes nothing holds no action. A named package moves while its tool is
  held, unless the installed tool is itself younger than the release age, which fails the plan. The
  report names each held tool with its reason.
- The specification states again that `apply` prints the catalog follow-up and does not write it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `plan-and-apply`: what makes a plan stale, held uv tools, and the restored catalog rule.
- `toolchain-command`: which commit gives a Homebrew publish time.

## Impact

The planners of every channel except mise, `channels/homebrew.py`, `channels/uv.py`, `plan.py`,
their tests, DR-0004, DR-0005, the product description, the upgrade guide and the changelog. A plan
saved before this Change is stale.
