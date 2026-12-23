## 1. What makes a plan stale

- [x] 1.1 Leave out of the digest what other software is installed or outdated; done when tests for
      Homebrew, npm and the App Store keep the digest while other software changes, and change it
      when a target does.
- [x] 1.2 Read a Homebrew publish time at the tap commit in Homebrew's metadata, for the plan and
      the census; done when tests read the request that names the commit.

## 2. uv review findings

- [x] 2.1 Plan no action when a compile changes nothing, and let a named package move while the tool
      is held for any reason; done when tests cover both and a refused compile.
- [x] 2.2 Report each held tool with its reason, outside the digest; done when a test reads each
      reason.
- [x] 2.3 State again that `apply` does not write the catalog; done when the specification has the
      rule.

## 3. Documentation

- [x] 3.1 Update DR-0004, DR-0005, the product description, the upgrade guide and `CHANGELOG.md`;
      done when Prettier's check passes.

## 4. Verification

- [x] 4.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.
- [x] 4.2 Have a reviewer who has not seen the Change review the whole diff; done when each finding
      is answered in code or in the design.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub, and
  reinstall the `toolchain` uv tool.
