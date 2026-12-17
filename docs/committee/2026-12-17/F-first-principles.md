# 专家 F：第一性原理与替代方案（2026-12-17）

> 委员会成员 F 的独立评审原稿。只读研究，未在本机实测。

**第一性原理与替代方案视角（含反方）**

**结论**：我判断很可能该选 A+，即「单一 manifest 生成各渠道声明，加一个只读对账」。不上 Nix。理由是 Nix 在 macOS 上管不了本机最大的两块（80 个 cask 和 92 个 App），Homebrew 仍得执行；省下的只有锁定这一项，而你已有 24h 年龄闸。

**1. 「统一纳管」的本质与维度**

本质是一句话：「期望态」有且只有一份声明，现实态可以被机器读出，两者的差距可见、可收敛，每次变更都可追溯。拆成八个维度，下面是本机今天的情况（依据是你给的 12-17 清点，未亲自重读）：

| 维度 | 现状 | 缺口 |
|---|---|---|
| 期望态声明 | Brewfile、Brewfile.uv，加手写 inventory.md | npm、mise、go、mas、手工 App 没有机读声明 |
| 单一事实源 | 同一事实写了多处，inventory 的计数是手写的 | 已出现计数漂移 |
| 版本锁定 | 24h 等待期；mise 有 lock | brew 没有锁（Brewfile.lock 不等于锁定版本） |
| 应用/对账 | `brew bundle`、uv 各自执行 | 没有一条命令能「按声明收敛」所有渠道 |
| 漂移检测 | supply-census.py 清点四渠道 | 只清点，不与期望态比对；mise、go、mas 不在其内 |
| 回滚 | upgrade-runbook | 回滚靠流程，没有机制 |
| 审计/来源 | supply-chain.md、git 记录 | 够用 |
| 渠道分工 | Brew-first，一个工具一个属主 | 规则已有，没有机器检查 |

最缺的是第二、第五两项（单一源、对账），锁定和回滚其次。

**2. 方案对比**

| | A 生成式清单 | B 全量 Nix | C Nix 只做声明/锁定 | D mise/aqua/topgrade 组合 | E 维持现状 |
|---|---|---|---|---|---|
| 契合度 | 高 | 中 | 中 | 中低 | 低 |
| 迁移成本 | 小（约 1–2 天，我估计，未测） | 大 | 中 | 中 | 0 |
| 日常维护 | 低 | 中高（nixpkgs 滞后、flake 升级、nix-darwin 版本跟随） | 中 | 中 | 低，但漂移持续 |
| 回退 | 删生成器即可 | 有 generations，但 cask 与 mas 不在其中 | 同左 | 易 | — |
| 覆盖度 | 全渠道 | CLI 好，cask 与 mas 仍靠 brew | 声明层覆盖，执行仍分渠道 | 只覆盖 CLI | 只靠清点 |
| 风险 | 低 | 中高（见第 5 点） | 中（多一层真相源） | 低 | 低 |
| 与 Brew-first 冲突 | 无 | 有：安装属主换成 Nix，brew 退为 cask 执行器 | 轻微 | 无 | 无 |

D 中的 topgrade 会绕过 24h 闸和「一个会话改 brew」的规则，不建议。

**3. 推荐终态与第一步**

终态：一份 `tools.toml` 作为唯一声明（渠道、名称、属主、版本策略、理由）。由它生成 Brewfile、Brewfile.uv、npm 列表、mise 配置和 inventory 的计数段，生成物不手改。再加一个只读的 `census --diff`：把现实态和 manifest 逐渠道比对，报出「多了、少了、版本不同」，沿用现有静默基线与 24h 闸，不自动修复。

第一步：让 supply-census.py 的输出和 inventory.md 的计数、版本改为命令生成，并把它与现有 Brewfile 做一次 diff。这对应你此前的选项 1 加选项 3 的合并。
明确不做：
- 不引入 Nix、topgrade、chezmoi。
- 不为 80 个 cask 另造锁定。
- 不做自动 apply。
- 不新建定时任务，按「建任务的门槛」两问，这件事答不上来。

**4. 是否有更本质更小的做法**

有，就是第 3 点。「声明生成物 + 对账」的收益主要在单一源和漂移检测，这两项正是缺口最大处。我判断它拿到 Nix 约 80% 的收益，成本约为十分之一（这是我的判断，没有测量）。Nix 真正多出来的只有「内容寻址的逐包锁定」，对 agent 密集的单用户机器，它可能值得，也可能不值得。可以等 manifest 稳定后，只对「构建必须可复现」的那个 CI 工具子集单独评估。

**5. 风险与未证实**

已核实的事实：
- nix-homebrew 只安装并固定 Homebrew 本体，不管理其中的包。（https://github.com/zhaofengli/nix-homebrew）
- 它自己的 README 写明，额外 prefix 会失去大部分 bottle。（同上）
- 2026 年多篇指南都采用「CLI 交给 Nix、GUI 留给 Homebrew cask」的分工，原因是 .app 与 Nix store 不合。（https://corvus-dev.com/blog/nix-darwin-on-my-mac/ ，https://monogram.io/blog/declarative-macos-with-nix-a-practical-guide）
- Determinate Nix 与 nix-darwin 会争夺 `/etc/nix/nix.conf` 和守护进程，要在 nix-darwin 里关掉它自己的 Nix 管理。（同上）
- 报告称 Homebrew 6.0 的 `HOMEBREW_REQUIRE_TAP_TRUST` 曾让 `darwin-rebuild switch` 里的 `brew bundle` 失败。你本机是 11 个 tap，这一点值得留意。（https://mattmichie.com/2026/02/14/nixifying-my-dotfiles/ ，这是博客的说法，我没有复现）
- nix-darwin 要求 Apple Silicon，26.05 是最后一个支持 Intel 的版本。（https://github.com/nix-darwin/nix-darwin）

未证实：
- nix-darwin 的 `homebrew.*` 模块对 cask 版本的固定能力，这次抓取的页面没写到，要读该模块文档才能确认。
- Nix 在 macOS 大版本升级后的稳定性，以及 Darwin 27 上的支持情况，我没有查到一手资料。
- 方案 A 的工作量是我估的。
- 本机各项计数我没有亲自重读。

与主流意见相反之处：社区偏好「上 Nix 才算纳管」。我的判断是，对本机（单用户、cask 与 App 占大头、有 24h 闸与单一属主规则）这是过度设计，Nix 会新增一个属主层，与「如非必要勿增实体」冲突。

**我没做的**：没有亲自核对本机清点，也没有读 nix-darwin 的 homebrew 模块文档。

Sources:
- https://github.com/zhaofengli/nix-homebrew
- https://github.com/nix-darwin/nix-darwin
- https://corvus-dev.com/blog/nix-darwin-on-my-mac/
- https://monogram.io/blog/declarative-macos-with-nix-a-practical-guide
- https://mattmichie.com/2026/02/14/nixifying-my-dotfiles/
