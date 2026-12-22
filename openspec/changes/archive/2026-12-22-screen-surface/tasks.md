## 1. Configuration

- [x] 1.1 Move the ETHOS pin in `.config/mise/config.toml` to `0.2.0-beta.18` and regenerate
      `.config/mise/mise.lock`; done when `mise install --locked` installs beta.18 and the lane's
      `ethos status` names it.
- [x] 1.2 Declare `[screen] modules = ["src/toolchain_management/cli.py"]` in
      `.ethos/profile.toml`; done when `ethos status` reports no `repository_profile_invalid` and
      no `screen-output` or `structured-logging` gap, and no unknown-key warning.

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, coverage, OpenSpec validation and Prettier
      pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
