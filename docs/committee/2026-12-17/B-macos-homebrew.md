# 专家 B：macOS 平台与 Homebrew 整合（2026-12-17）

> 委员会成员 B 的独立评审原稿。只读研究，未在本机实测。

**1. 结论**

从 macOS 与 Homebrew 整合的角度看，Nix 能接管「Homebrew 本体的版本与 tap」和「声明式清单加一键对账」，接不了 cask、mas、自更新 app 和 license 软件的实际安装与更新。本机最稳的做法是：保留 Homebrew 作为 GUI 与受限软件的唯一属主，只把命令行工具、可复现的构建环境（devshell）选择性放进 nixpkgs。是否值得上 nix-darwin，我判断可能不值得（见第 4 节）。

**2. 关键事实与证据**

- **nix-darwin 的 homebrew 模块只是 `brew bundle` 的外壳，它不安装 Homebrew。** `homebrew.enable` 靠 Brewfile 管理 taps、brews、casks、masApps、vscode、goPackages 和 cargoPackages，Homebrew 本身要自己先装。来源：[nix-darwin 手册](https://nix-darwin.github.io/nix-darwin/manual/index.html)。
- **`onActivation` 的关键选项**（同一手册）：
  - `autoUpdate` 和 `upgrade` 默认都是 false，即默认不升级，与本机的「24h 升级等待期」天然兼容。
  - `cleanup` 取 none、check、uninstall、zap 四档。`check` 在出现清单外软件时会让整次 activation 失败，其余变更全部不生效。
- **tap 信任（trusted）：** Homebrew 6.0.0 起默认开启 `HOMEBREW_REQUIRE_TAP_TRUST`。未受信的第三方 tap，formula 会中止 activation，cask 则被静默跳过。nix-darwin 的 `taps.*.trusted` 默认为 false；`brews` 和 `casks` 的 `trusted` 默认为 true，但只对写成 `user/repo/name` 的全名有效。来源：同一手册。本机有 11 个 tap，迁入时必须逐个声明。
- **`masApps` 的已知缺陷：**
  - 手册仍写「从清单删掉的 mas 应用不会被卸载」，但 [nix-darwin#1860](https://github.com/nix-darwin/nix-darwin/issues/1860) 指出这已过时。Homebrew 5.1.14 起，cleanup 为 uninstall 或 zap 且至少有一个 `masApps` 条目时，会卸载所有清单外的 App Store 应用。该 issue 提议增加 `cleanupMasApps` 开关，我没核实是否已合入。
  - activation 在 sudo 下运行，App Store 的认证绑在 GUI 用户会话上，新机器上会报 Redownload Unavailable，见 [#1694](https://github.com/nix-darwin/nix-darwin/issues/1694)，其中提到有修复提交 038da1c，但我没核实它是否已发布。
  - 未登录 App Store 时，整个 activation 会失败。社区也有「hang」的报告：[Discourse](https://discourse.nixos.org/t/nix-darwin-homebrew-masapps-is-hanging/60828)。
  - 已安装的 mas 应用有更新可用时，bundle 也可能失败：[mas#1221](https://github.com/mas-cli/mas/issues/1221)。
- **nix-homebrew（zhaofengli）与 nix-darwin 的分工：** nix-homebrew 只装 Homebrew 本体并 pin 版本，可选地用 flake input 声明 tap；它不管任何包，包仍由 nix-darwin 的 `homebrew.*` 管。
  - `autoMigrate = true` 可自动迁移官方脚本装的 Homebrew。
  - `mutableTaps = false` 时，tap 目录变成只读的 store 路径，未声明为 input 的 tap 无法再 `brew tap`。
  - 来源：[README](https://github.com/zhaofengli/nix-homebrew)。
- **来自 Nix 管理 tap 的 cask 会失败：**
  - 主因是 tap 的键名没有写成 `owner/homebrew-name`，报 No Cask：[#15](https://github.com/zhaofengli/nix-homebrew/issues/15)、[#54](https://github.com/zhaofengli/nix-homebrew/issues/54)。
  - 另有 `mutableTaps=false` 加 `cleanup=uninstall` 时 `brew cleanup` 无输出退出 1 的报告：[#172](https://github.com/zhaofengli/nix-homebrew/issues/172)，该条我没查到结论。
  - cask 被上游改名会导致每次升级反复卸载：[#106](https://github.com/zhaofengli/nix-homebrew/issues/106)。
  - trust 条目从清单删除后不会自动清理，要手动 `brew untrust`（README）。
- **macOS 大版本升级：** Apple 会重置 /etc/zshrc，Nix 的 shell hook 丢失，看起来像 nix 没了，其实 store 完好。Determinate 安装器的 nix-hook LaunchDaemon 会自动 repair：[Lobsters 讨论](https://lobste.rs/s/ydtdya/nix_survival_mode_macos_upgrades_won_t)。另有 /nix 卷升级后不挂载的报告：[#1261](https://github.com/DeterminateSystems/nix-installer/issues/1261)；在 Tahoe 上是 BTM 后台任务管理阻止 LaunchDaemon 开机加载：[mgaebler.me](https://mgaebler.me/en/blog/nix-macos-tahoe-btm-blocks-launchdaemons/)。该文只涉及 Tahoe，本机是 Darwin 27.2.0，是否同样受影响未证实。
- **PATH 与归属（推理，没有逐条找到出处）：**
  - nix-darwin 会把 `/run/current-system/sw/bin` 放进 PATH。Homebrew 与 nixpkgs 同名工具谁优先，由 PATH 顺序决定，必须显式规定。
  - `/Applications` 由 cask 和 mas 写入。
  - `/usr/local/bin` 的 20 个入口是 app 自带，不应让任何包管理器接手。
- **GUI 自更新和 license 的问题（推理）：** 自更新 app 会绕过包管理器，Nix store 只读，两者天然冲突。Homebrew 的 `greedy` 选项只是一个折中，见上述手册。License 激活写在用户目录，与包管理器无关，但迁移时要保留原 app 的数据。

**3. 渠道划分（推理，基于上述事实）**

- **必须留在 Homebrew：**
  - 全部 80 个 cask，以及 Qoder、Synology Drive、magpie 这 3 个有同名 cask 的手工装 app，建议并入 cask。
  - mas 的 21 个应用。
  - LightXtreme VPN 和企业微信：没有 cask 或带 license 与自更新，继续手工管，登记在清单里。
  - 需要系统扩展、特权 helper 或 LaunchDaemon 的软件。
- **可以进 nixpkgs：** 纯命令行 formula，如 jq、ripgrep、fd。以及各仓库的构建环境（flake devShell 锁定编译器和工具版本）。
- **不建议迁：** uv、npm、pnpm、mise、go 这类按语言生态管理的，各自已有属主。

**4. 风险、代价、未证实，以及我与主流意见的分歧**

- **与主流相反：** 主流做法是用 nix-darwin 加 nix-homebrew 加 `cleanup="zap"` 一把管全机。对本机（单用户、约 15 个仓库、GUI 软件多）我判断很可能得不偿失。
  - 本机已有 Brewfile、supply-census 和 24h 等待期。再加一层 Nix，就多出第二个包管理器，违背「一个工具一个属主」和「勿增实体」。
  - 最大的实际风险是 `cleanup` 误删，对 mas 尤甚（#1860）。
  - 折中方案：不上 nix-darwin，只用 Nix 做每仓库的 devShell；或者先用 nix-darwin 的 `cleanup="check"`，只报告差异、不删除。
- **代价：** 引入 /nix 卷、守护进程和一个需在大版本升级后维护的安装器钩子；binary cache 之外的构建耗时没有测量；本机 CI 对 Nix 的需求我没有评估。
- **未证实：**
  - nix-darwin 目前的 activation 用户上下文是否已修复。
  - `cleanupMasApps` 是否已合入。
  - 本机 Darwin 27.2.0 上 Nix 的兼容状态。
  - Homebrew 7.0.x 与 nix-homebrew 的版本是否匹配，我没有查 nix-homebrew 的发布页。

我没有核对的部分：nixpkgs 中具体包的覆盖率（对本机 209 个 leaves 的覆盖比例），这需要在本机做只读比对。

Sources:
- https://nix-darwin.github.io/nix-darwin/manual/index.html
- https://github.com/zhaofengli/nix-homebrew
- https://github.com/nix-darwin/nix-darwin/issues/1860
- https://github.com/nix-darwin/nix-darwin/issues/1694
- https://github.com/mas-cli/mas/issues/1221
- https://discourse.nixos.org/t/nix-darwin-homebrew-masapps-is-hanging/60828
- https://github.com/zhaofengli/nix-homebrew/issues/15
- https://github.com/zhaofengli/nix-homebrew/issues/54
- https://github.com/zhaofengli/nix-homebrew/issues/172
- https://github.com/zhaofengli/nix-homebrew/issues/106
- https://lobste.rs/s/ydtdya/nix_survival_mode_macos_upgrades_won_t
- https://github.com/DeterminateSystems/nix-installer/issues/1261
- https://mgaebler.me/en/blog/nix-macos-tahoe-btm-blocks-launchdaemons/
