# 专家 E：运维成本、故障模式与回退（2026-12-17）

> 委员会成员 E 的独立评审原稿。只读研究，未在本机实测。

**一、结论**

我判断（很可能）本机不该上 Nix。真实代价是多一层要持续有人盯的基础设施：macOS 大版本升级后的启动项修复、/nix 卷、nixpkgs 滞后，加上专有的 Nix 语言。这些换来的可复现性，本机用 Brewfile 加生成式清单就能拿到大部分。失稳时能退，但要手工收拾，并且有一步会误删整个 store。

**二、关键事实与证据**

以下均为「事实」，来自 2026-12-17 当日搜索，我没有在本机验证过。

- **磁盘**：
  - 典型桌面 store 约 20 GB 到 31 GB，疏于清理的可到 100 GB。一例清理后降到 44 GB，另一例用 `--delete-older-than 2d` 释放约 22.8 GiB。
  - 旧 generation 是 GC root，`nix-collect-garbage -d` 只管当前用户，系统 profile 要 root 才能清。
  - 项目里的 `result` 软链和 `.direnv` 也会钉住 store 路径。
  - 来源：[NixOS Discourse 磁盘占用](https://discourse.nixos.org/t/disk-usage-for-nix-store-speaking-of-bloat/74217)、[Storage optimization](https://wiki.nixos.org/wiki/Storage_optimization)。
  - 本机约 15 个仓库同时做构建和 CI，我判断 store 很可能落在 30 GB 以上，需要 `nix.gc` 定时清理加 `optimise`。这是我的推算，未测。
- **macOS 升级故障**：
  - 经典故障是升级覆盖 `/etc/zshrc`，`nix` 命令消失，store 本身完好。来源：[NixOS/nix #3616](https://github.com/NixOS/nix/issues/3616)、[Discourse 12.1 后命令丢失](https://discourse.nixos.org/t/nix-commands-missing-after-macos-12-1-version-upgrade/16679)。
  - 更新的是 Tahoe 的情况。后台任务管理（BTM）把 Nix 的 LaunchDaemon 判为未授权，重启后 `/nix` 为空、守护进程没起来。手工 `launchctl bootstrap` 只管到下次重启，要去「登录项与扩展」里打开两个名为 sh 的项。该文作者预期这类故障会在未来版本复发，这是他的判断。文中 store 卷为 78 GB。来源：[mgaebler.me，2026-04-11](https://mgaebler.me/en/blog/nix-macos-tahoe-btm-blocks-launchdaemons/)。
  - 该文还警告：官方安装器会建议 `diskutil apfs deleteVolume "Nix Store"`，照做会抹掉整个 store。
  - 本机是 Darwin 27.2.0（我无法确认这个版本是否有同类问题）。未证实：针对此版本的故障报告，我没查到。
- **nixpkgs 构建失败**：
  - 2025-07 的 [nixpkgs #424291](https://github.com/NixOS/nixpkgs/issues/424291) 里有评论称，arm darwin 上每周都有包「莫名其妙」坏掉。这是个人说法。
  - [#418695](https://github.com/nixos/nixpkgs/issues/418695)（2025-06）和 [#476794](https://github.com/nixos/nixpkgs/issues/476794)（2026-01）都是 aarch64-darwin 上 `nix` 自身构建失败，Hydra 能复现，后者被标为 channel blocker。
  - 缓存缺包时从源码构建的耗时，我没查到公开数字，未证实。
- **与 Determinate 的兼容**：使用 Determinate Nix 时，nix-darwin 需要 `nix.enable = false`。3.15.2（2026-01）起，其 nix-darwin 模块不再要求手动设置。来源：[Determinate 博客](https://determinate.systems/blog/nix-darwin-updates/)、[Use Determinate with nix-darwin](https://docs.determinate.systems/guides/nix-darwin/)。上游文档仍写明 nix-darwin 与 Determinate 并不完全兼容（2025-08 的 Discourse 评论转述，我没读到原文）。
- **nix-darwin 升级破坏先例、nixpkgs 版本滞后的量化数字、学习曲线的量化数据、维护者人数**：均未找到一手数据，未证实。

**三、故障模式与回退**

| 故障 | 症状 | 回退 |
|---|---|---|
| 升级覆盖 `/etc/zshrc` | `nix` 找不到，store 完好 | 补回 Nix 块，或写进 `~/.zshrc`（Apple 不改它） |
| BTM 拦截 LaunchDaemon | `/nix` 为空，daemon 没起 | 在登录项里允许两个 sh；先只读检查：`sudo sfltool dumpbtm` |
| 磁盘涨满 | 构建失败、空间不足 | `nix-collect-garbage -d`（系统 profile 要 root）、`optimise` |
| nixpkgs 某包构建失败 | eval 或 build 错误 | 回退到上一个 generation 或锁定的 flake |
| 卸载失败 | 安装器报检测到 nix-darwin | 先卸 nix-darwin（`darwin-uninstaller`），再 `sudo /nix/nix-installer uninstall` |

- 卸载时会清理 daemon plist、shell 配置、nixbld 用户和组、`/nix` 目录和 Nix Store APFS 卷。来源：[Determinate 失败恢复指南](https://docs.determinate.systems/troubleshooting/installation-failed-macos/)、[issue #150](https://github.com/DeterminateSystems/determinate/issues/150)。
- 残留要手查：钥匙串里的卷条目、`/etc/fstab` 与 `/etc/synthetic.conf` 中的 nix 行、旧版的 `org.nixos.*` plist。空的 `/nix` 目录重启后消失。
- 卸载后是否「干净」没有一手保证，需要事后核对。Homebrew 路径本身不受影响，回退后仍是原样。
- 卸载失败的原因之一是 `darwin-rebuild` 仍在用户 profile 里，被误判为 nix-darwin 还在。来源：issue #150。

**四、与轻量方案的总成本比较**

- 轻量方案（Brewfile 加生成式清单）：
  - 无新增守护进程，不动 `/etc` 和 APFS 卷，升级后不会丢 PATH。
  - 回退等于 `git revert` 加 `brew bundle`。
  - 缺点是没有 generation 级的整体回滚，也没有内容寻址。
- Nix：
  - 多出 30 GB 以上的 store 和一个 launchd 守护进程，还要学 Nix 语言。
  - 每个 macOS 大版本都要预留一次修复窗口。
  - 本机的 80 个 cask、92 个 /Applications 应用、mas 应用，Nix 管不了或管得很别扭。我的判断，没有逐项核实。
  - 维护者是 agent 加定时任务，上述窗口出了事没人可立即介入。
- 数字上我没有测过两者的工时，只能给方向：Nix 的持续成本更高，收益集中在可复现的 CLI 工具和开发环境。

**五、风险与未证实**

- 与主流相反的一点：Nix 社区常说「Nix 是统一管理工具链的正解」。对多用户、多机器的团队成立；对一台单人单机的构建机，我不认同。
- 备选做法：只在个别仓库用 `devenv` 或 `nix shell` 做隔离环境，不接管全机。这样仍要装 Nix，也会遇到上述 BTM 问题。我判断风险小于全机纳管，但没有验证。
- 未证实：Darwin 27 上的故障报告；缓存缺包时的源码构建耗时；nix-darwin 升级破坏的具体先例；nixpkgs 滞后的数字；一人加 agent 维护的实际工时。
- 没查或没核实：我没有读 nix-darwin 仓库的 issues 或 changelog，所以「升级破坏先例」是空白。
- 另外，我没有碰本机任何文件，也没有安装任何东西。

Sources:
- [NixOS Discourse：磁盘占用](https://discourse.nixos.org/t/disk-usage-for-nix-store-speaking-of-bloat/74217)
- [NixOS Wiki：Storage optimization](https://wiki.nixos.org/wiki/Storage_optimization)
- [NixOS/nix #3616](https://github.com/NixOS/nix/issues/3616)
- [Discourse：12.1 升级后命令丢失](https://discourse.nixos.org/t/nix-commands-missing-after-macos-12-1-version-upgrade/16679)
- [mgaebler.me：Tahoe 与 BTM](https://mgaebler.me/en/blog/nix-macos-tahoe-btm-blocks-launchdaemons/)
- [nixpkgs #424291](https://github.com/NixOS/nixpkgs/issues/424291)
- [nixpkgs #418695](https://github.com/nixos/nixpkgs/issues/418695)
- [nixpkgs #476794](https://github.com/nixos/nixpkgs/issues/476794)
- [Determinate 与 nix-darwin 兼容](https://determinate.systems/blog/nix-darwin-updates/)
- [Use Determinate with nix-darwin](https://docs.determinate.systems/guides/nix-darwin/)
- [Determinate：安装失败恢复](https://docs.determinate.systems/troubleshooting/installation-failed-macos/)
- [Determinate issue #150](https://github.com/DeterminateSystems/determinate/issues/150)

没做或没核实的：Darwin 27.2.0 上的 Nix 故障报告、nix-darwin 仓库本身的升级破坏记录、缓存缺包的源码构建耗时，以及两种方案的实际工时。
