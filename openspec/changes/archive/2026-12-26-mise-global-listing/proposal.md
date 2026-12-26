## Why

On 2026-12-26 the owner had `github:HengYangDS/ethos@0.3.0-beta.1` installed as the global mise
tool with `mise use -g`. Run from `~/projects/toolchain-management`, whose own mise config pins the
same tool to the same version, `mise ls --global --json` listed two tools and left `ethos` out;
run from `/tmp` it listed three. The toolchain's mise reconcile and plan read the global tools
through that command in the caller's directory, so a global tool that a project also pins is
invisible there and a catalog entry for it can read as missing.

## What Changes

- The mise channel reads the global tools with `mise -C / ls --global --json`, so neither the caller's directory nor a config file in the home directory can shadow a global tool.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `toolchain-command`: the global mise tools are read from the home directory whatever the
  caller's directory pins.

## Impact

`channels/mise.py` and its tests.
