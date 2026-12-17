# 专家 C：本机现状映射与迁移路径（2026-12-17）

> 委员会成员 C 的独立评审原稿。只读研究，未在本机实测。

**1. 结论**

Nix 能干净接管的只有 CLI 这一层，约占 formula 的大半，其余 cask、mas、LaunchAgent、手工 app 仍得靠 Homebrew 或 nix-darwin 里的 `homebrew.*` 选项。所以是「Nix 当顶层声明、Homebrew 继续当 GUI 和长尾的后端」，不是「统一成 Nix」。我判断很可能值得做一个小试点，不值得整机迁。全迁估 15–25 个会话。试点（只管约 30 个 CLI 加 1 个 devshell）估 2–3 个会话。

**2. 渠道映射**

依据：检索结果称 CLI 在 nixpkgs 覆盖好，GUI 弱；常见分工是 CLI 走 nixpkgs、GUI 走 cask（[davi.sh](https://davi.sh/blog/2024/01/nix-darwin/)、[Matt Michie 2026-02](https://mattmichie.com/2026/02/14/nixifying-my-dotfiles/)）。Michie 那篇说他的清单里除两个包名不同外都在 nixpkgs。nixpkgs 版本滞后的具体数字，我没查到，标未证实。

| 渠道 | 去向 | 理由 |
|---|---|---|
| formula 226（leaves 209） | 大半可进 nixpkgs，但建议先留 brew；逐个评估后再迁 | 常见 CLI（ripgrep、fd、jq、gh、uv、node、python）覆盖应无问题，但版本新旧未实测。Brew-first 规则和 24h 等待期都已绑定 brew。要迁的话，要先在 nixpkgs 里确认每个包的版本和属主 |
| cask 80 | 留 brew | nixpkgs 的 .app 支持不足。nix-darwin 的 `homebrew.casks` 可声明式管理，不用换渠道 |
| mas 21 | 留 brew（经 `homebrew.masApps`） | Nix 没有 App Store 渠道 |
| uv tool 28 | 留 uv | uv2nix 适合项目依赖锁定，不适合当全局 tool 管理器。迁过去是新增实体 |
| npm 10、pnpm 1 | 留 mise 和 pnpm 现状 | nixpkgs 打包 npm 全局包要写 buildNpmPackage，工作量大于收益。可核对 npm 11.21.3 和 mise 的 12.2.3 为何同机并存 |
| mise 2 | 可被 nix 取代，但不必 | 这 2 项都小。若引入 devshell，可让项目工具链走 nix，mise 只留 npm |
| go 1 | 留 go install，或写成 buildGoModule | 只有 1 个包，不值得 |
| ~/.local/bin 78 | uv shim 和 hermes 检出这类留原处 | 这些入口由别的工具写入，Nix 不是它们的属主 |
| /usr/local/bin 20 | 不动 | 是 app 自带入口，属主是各 app |
| LaunchAgent 23 | 可选，nix-darwin 有 `launchd.user.agents` | 23 个现有 plist 要逐个重写，收益在可审计。排到最后 |
| 本地模型 | 不动 | 本机另管 |
| MCP 配置 38 条 | 不动 | 是各 agent 自己的配置文件，Nix 无原生支持，home-manager 只能当文件分发 |
| 手工 app 5 个 | 留手工 | Qoder、企业微信等无 nixpkgs 包。magpie 若有 git 源码可考虑自打包，但优先级最低 |

**3. 迁移路径**

- 阶段 0（0.5 会话）：只读盘点。挑 30 个常见 CLI，在 search.nixos.org 对照 brew 版本，得出实测滞后表。回退：无改动。
- 阶段 1（1–2 会话）：用 Determinate Nix 安装器装 Nix，不带 nix-darwin，只用 flake 的 `devShell` 管 1–2 个项目。回退：`/nix/nix-installer uninstall`，它有安装回执 `/nix/receipt.json`（[Determinate 文档](https://github.com/DeterminateSystems/nix-installer)）。注意 Nix 会在 APFS 上新建一个卷，需先问 owner 同意。
- 阶段 2（2–3 会话）：引入 nix-darwin + nix-homebrew，把现有 Brewfile 原样搬进 `homebrew.*`，**不开 zap 清理**。回退：必须先跑 nix-darwin 卸载器，再卸 Nix。顺序反了会留下 `org.nixos.activate-system`，造成 SSL 证书损坏（[Determinate 排障文档](https://docs.determinate.systems/troubleshooting/installation-failed-macos/)）。
- 阶段 3（可选，3–6 会话）：把已验证版本不滞后的 CLI 逐个迁 nixpkgs，每迁一个就从 Brewfile 删一个。回退：把包移回 Brewfile。
- 阶段 4（可选）：LaunchAgent 用 nix-darwin 重写。

不建议迁：uv tool、npm 全局包、MCP 配置、本地模型、/usr/local/bin、~/.local/bin 里的 uv shim、手工 app、mas。

**4. 风险、代价、未证实**

- 与主流意见相反的一点：主流教程常把「全局统一到 nix-darwin」当目标。对本机这种 agent 密集、工具多由 uv 和 npm 带入的单用户机，我判断很可能收益小于成本，因为 Nix 不能成为大多数入口的属主，反而多出第三套属主，违背「一个工具一个属主」和「如非必要勿增实体」。
- 24h 等待期：nix 的 nixpkgs 版本绑定在 flake.lock 里，滞后天然存在，但它和本机 24h 等待期是两套机制，需要写明谁说了算。
- 安装代价：要新建 APFS 卷和一批 LaunchDaemon（Determinate 安装器的行为，依据其文档）。
- nix-darwin 和 nix-homebrew：`onActivation.cleanup = "zap"` 会删 Brewfile 外的包；tap 信任在 Homebrew 6.0 起有变化，brew bundle 在 switch 中可能因第三方 tap 中止（[nix-homebrew](https://github.com/zhaofengli/nix-homebrew)，来自检索摘要，本机 11 个 tap 的影响未证实）。
- 未证实：nixpkgs 对本机 226 个 formula 的实际覆盖率和版本滞后；Determinate Nix 的 Rosetta 或磁盘占用；`brew leaves` 里有多少是 nix 里同名但行为不同的包；这些都要靠阶段 0 实测。

跳过了什么：我没有逐个查 nixpkgs 版本，也没有核对 inventory.md、Brewfile 的内容，只用了你给的清点数字，未复核。
