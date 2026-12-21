## 1. Fix and test

- [x] 1.1 Resolve a uv move without pinning the tool to the index's newest version; done when a
      test shows the compile input holds `name[extras]` and the resolved version becomes the
      target.
- [x] 1.2 Skip a tool whose resolved version is the installed one or whose installed version is
      younger than the window; done when tests show an empty plan instead of a failure and no
      move back.
- [x] 1.3 State the target rule in the plan-and-apply spec; done when `openspec validate`
      passes.

## 2. Documentation

- [x] 2.1 Say in the upgrade guide that the target is the newest version the window allows;
      done when `mise run check` passes.

## 3. Verification

- [x] 3.1 Run `mise run check`; done when the suite, coverage, OpenSpec validation and Prettier
      pass.

## Workflow follow-up

- Full proof under a host ticket, archive the Change, land on `dev`, publish to GitHub.
- Reinstall the installed `toolchain` uv tool from the accepted checkout.
- Run `toolchain plan upgrade` with no target on the host and confirm the plan builds.
