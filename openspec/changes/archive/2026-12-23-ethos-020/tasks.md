## 1. Move the pin

- [x] 1.1 Set `github:HengYangDS/ethos` to `0.2.0` in `.config/mise/config.toml`; done when the
      file names `0.2.0`.
- [x] 1.2 Regenerate `.config/mise/mise.lock` for `0.2.0`; done when the lock names the v0.2.0
      assets for linux-arm64, linux-x64 and macos-arm64.
- [x] 1.3 Select the `0.2.0` runtime with `ethos hook install --runtime`; done when
      `ethos --version` reports `0.2.0`.

## 2. Verification

- [x] 2.1 Run `mise run check`; done when the suite, OpenSpec validation and Prettier pass.
- [x] 2.2 Check `ethos status --json` passes and `toolchain reconcile` reports all 9 channels
      agreeing.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
