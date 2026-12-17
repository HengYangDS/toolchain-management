---
template: doc
theme: auto
title: Nix 与统一纳管工具链
subtitle: 本机工具链的本质、Nix 的边界与推荐路径
file: nix-toolchain
source: 2026-12-17 · 专家委员会与红队
---

结论：不上 Nix 做全机纳管。本机保留 Brew-first，统一纳管落在「一份清单 → 各渠道声明 → 只读对账」。Nix 只在仓库级 devShell 上试点。

## 结论

```callout ok 推荐终态
不上 Nix 做全机统一纳管。Homebrew 管 formula、cask、mas；uv、npm、pnpm、mise、go 各归各属主。统一纳管靠三件事：一份清单、各渠道执行、只读对账。
```

- 现在最缺的不是包管理器，是单一事实源和跨渠道对账。
- Nix 只在 1–2 个仓库的 devShell 上试点，不接管主机。
- 是否考虑 Nix 顶层声明，等一次只读 dry-run 的实测结果再定。

## 本机现状

2026-12-17 实测清点；17:25 登记 22 项与 `rust`、`hyperframes`、`whisper.cpp` 之后，formula 238、cask 92、npm 11。

| 渠道             | 数量              | 声明在哪                  |
| ---------------- | ----------------- | ------------------------- |
| Homebrew tap     | 11                | tools.toml → Brewfile     |
| Homebrew formula | 238（leaves 218） | tools.toml → Brewfile     |
| Homebrew cask    | 92                | tools.toml → Brewfile     |
| Mac App Store    | 21                | tools.toml → Brewfile     |
| npm 全局包       | 11                | tools.toml → Brewfile     |
| go 工具          | 1                 | tools.toml → Brewfile     |
| uv 工具          | 28                | tools.toml → Brewfile.uv  |
| mise 全局        | 2                 | tools.toml                |
| pnpm 全局        | 1                 | tools.toml                |
| MCP 服务器       | 38                | inventory.md              |
| /Applications    | 92                | 92 cask + 21 mas 大体覆盖 |
| 用户 LaunchAgent | 23                | 无                        |

已有：`brew bundle check --no-upgrade` 通过；`brew bundle cleanup` 无未声明项；`tools-manifest.py reconcile` 只读对账 9 个渠道；`supply-census.py` 清点四渠道并带 24 小时年龄闸。

缺口：

- inventory.md 的计数与版本是手写，已出现 15 处漂移。
- 对账对 uv 主需求与钉版、非 leaf 的按请求安装是盲的。
- 没有版本锁与机制化的回滚。

## 统一纳管的本质

期望态只有一份声明。现实态可以机器读出。差距可见、可收敛。每次变更可追溯。

| 维度        | 本机现状                                      | 缺口                         |
| ----------- | --------------------------------------------- | ---------------------------- |
| 期望态声明  | tools.toml 生成 Brewfile、Brewfile.uv         | uv 主需求与钉版未入清单      |
| 单一事实源  | tools.toml                                    | inventory.md 的计数仍手写    |
| 版本锁定    | 24 小时等待期                                 | brew 不锁版本                |
| 应用 / 对账 | tools-manifest.py reconcile 只读对账 9 个渠道 | 两条盲区：uv 主需求、非 leaf |
| 漂移检测    | reconcile 与 supply-census.py                 | 不与声明比对的部分仍靠人     |
| 回滚        | upgrade-runbook 靠流程                        | 没有机制                     |
| 审计 / 来源 | supply-chain.md、git                          | 够用                         |
| 渠道分工    | Brew-first，一个属主                          | 没有机器检查                 |

## Nix 是什么

```flow LR
flake.nix -> flake.lock: 固定输入
flake.lock -> derivation: 求值
derivation -> Nix store: 按哈希存放
Nix store -> profile: 当前一代的软链
profile -> generation: 切换与回滚
```

| 概念                 | 一句话                                                 |
| -------------------- | ------------------------------------------------------ |
| /nix/store           | 每个包一个路径，路径含全部输入的哈希                   |
| derivation           | 把源码、依赖、脚本当输入，算出唯一输出路径             |
| flake + flake.lock   | 声明输出；锁文件固定 nixpkgs 等输入的修订              |
| profile / generation | 当前环境是软链；切换即生效，可回退上一代               |
| 二进制缓存           | cache.nixos.org 按哈希分发；签名证明来源，不证明可复现 |

2026 年底：Nix 2.36.0 是最新稳定。上游 flakes 仍标 experimental；Determinate Nix 视其稳定。nix-darwin 要求 Apple Silicon。

## Nix 在本机的边界

| 渠道             | 数量   | Nix 的角色                          | 判定              |
| ---------------- | ------ | ----------------------------------- | ----------------- |
| Homebrew formula | 238    | nixpkgs 可替代；homebrew 模块可声明 | warn 可迁，暂不迁 |
| Homebrew cask    | 92     | 只能声明，安装仍靠 brew             | no 留 brew        |
| Mac App Store    | 21     | 只能声明 masApps；删除不自动执行    | no 留 mas         |
| uv 工具          | 28     | uv2nix 面向项目依赖，不适合全局     | no 留 uv          |
| npm / pnpm       | 11 / 1 | 打包成 nix 包成本高                 | no 留原属主       |
| mise             | 2      | 可替代，但只有 2 项                 | no 留 mise        |
| go               | 1      | 可写 buildGoModule                  | no 留 go          |
| LaunchAgent      | 23     | 可声明，需逐个重写                  | no 暂不动         |
| MCP 配置         | 38     | 配置数据，不是软件包                | no 不动           |
| 手工 app         | 5      | 4 个有同名 cask；LightXtreme 没有   | warn 待定         |

## 委员会与红队

| 委员 | 视角              | 结论                               |
| ---- | ----------------- | ---------------------------------- |
| A    | Nix 原理与生态    | 小范围试点，不上全盘接管           |
| B    | macOS 与 Homebrew | GUI 留 brew；nix-darwin 很可能不值 |
| C    | 本机现状映射      | 小试点；全迁 15–25 个会话          |
| D    | 供应链安全        | 不上；最多试 devShell              |
| E    | 运维与回退        | 不上；轻量方案 TCO 更低            |
| F    | 第一性原理        | 不上；清单生成 + 只读对账          |
| 红队 | 反驳共识          | 声明层可覆盖 brew 清单；成本仍高   |

```callout info 红队点到了什么
nix-darwin 的 homebrew 模块 + nix-homebrew 能把 taps、formula、cask、mas 写进同一份 flake。flake.lock 还能固定 tap 与 Homebrew 本体。所以「Nix 只能接 CLI」只说对了 nixpkgs 那一半。

但执行仍是 brew bundle。mas 删除不自动执行。Homebrew 7 与 Darwin 27 的兼容未证实。它是「一份声明」的另一种写法，不是省事的方案。
```

## 方案对比

| 方案                     | 单一源              | 锁定                   | 回退     | 成本 | 结论            |
| ------------------------ | ------------------- | ---------------------- | -------- | ---- | --------------- |
| A+ 清单生成 + 对账       | 全渠道              | 无内容锁               | 删生成器 | 小   | ok 第一步       |
| B 全量 Nix               | brew 与 nixpkgs     | flake.lock 锁 Nix 输入 | 世代回滚 | 大   | no 不上         |
| C Nix 顶层声明           | brew 清单 + nixpkgs | 锁 tap 与 nixpkgs      | 世代回滚 | 中高 | warn 待 dry-run |
| D mise / aqua / topgrade | 只 CLI              | mise 有 lock           | 易       | 中   | no 不上         |
| E 维持现状               | 分散                | 仅 24h 闸              | 靠流程   | 0    | no 不上         |

## 推荐路径

```timeline
现在 | 补单一源 | 已落地并提交：tools.toml 生成 Brewfile 与 Brewfile.uv，reconcile 只读对账（notes 41aa97a 起，至 d47ebf8）
下一步 | 集中到本仓库 | 按 docs/plan-2026-12-17.md 阶段 2，把清单、脚本、清点与 runbook 迁到 toolchain-management
暂缓 | Nix 试点 | owner 16:00 决定暂不做 Nix 采用决定
暂缓 | Nix 顶层声明 | 只读 dry-run：cleanup=check 对 Brewfile 零差异才继续
```

## 不做什么与未证实

```callout warn 明确不做
- 不装 Nix 做全机纳管；不上 nix-darwin 全盘接管；不设 cleanup = "zap"。
- 不迁 uv、npm、pnpm、mise、go、MCP、本地模型、LaunchAgent、手工 app。
- 不自动 apply；不自动修复；不新建定时任务。
```

未证实：

- Darwin 27.2.0 上 Nix 的安装与兼容。
- nix-homebrew 与 Homebrew 7.0.21 的兼容。
- cleanup = "check" 对本机 238/92/21 是否零差异。
- nixpkgs 对本机 238 formula 的覆盖与版本滞后。

## 来源

- [nix-darwin 手册](https://nix-darwin.github.io/nix-darwin/manual/index.html)
- [nix-homebrew](https://github.com/zhaofengli/nix-homebrew)
- [Determinate 与 nix-darwin](https://docs.determinate.systems/guides/nix-darwin/)
- [Nix 2.36.0 公告](https://discourse.nixos.org/t/nix-2-36-0-released/81345)
- [Nix 手册：flakes](https://nix.dev/manual/nix/stable/command-ref/new-cli/nix3-flake.html)
- [Homebrew Bottles](https://docs.brew.sh/Bottles)
- [可复现报告](https://reproducible.nixos.org/nixos-iso-minimal-r13y/)
