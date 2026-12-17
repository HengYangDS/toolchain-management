# 专家 A：Nix 原理与生态（2026-12-17）

> 委员会成员 A 的独立评审原稿。只读研究，未在本机实测。

**1. 结论**

Nix 是「以包的全部输入算哈希、按哈希存放」的构建与部署系统。同一份声明得到同一份文件树，换版本即换路径，回滚就是切换链接。我判断它从原理上能把「统一纳管」从「各包管理器各记一份清单、事后核对漂移」升级为「一份锁定的声明生成整套环境」。但本机的工具来源很杂（80 个 cask、21 个 mas、92 个 App、23 个 LaunchAgent），Nix 只适合接管其中的 CLI 与开发工具链。我的建议是在这台机器上做小范围试点，形态是「Determinate Nix 或上游 Nix + 一个 flake + 仓库内的 devShell」，不上 nix-darwin 全盘接管。这是推理，不是实测。

**2. 关键事实与证据**

以下均为我今天（12-17）读到的页面，不是本机实测。

- **最新稳定版**：Nix 2.36.0，2026-11-19 公告，发布说明页标 11-16；endoflife.date 也列它为最新。2.35 是 2026-06-22，约 6 周一个小版本，节奏看上去有拉长。
  - https://discourse.nixos.org/t/nix-2-36-0-released/81345
  - https://nix.dev/manual/nix/2.36/release-notes/rl-2.36.html
  - 2.36 新增 NixOS/nix-installer，支持 aarch64-darwin，仅多用户；x86_64-darwin 被删除，对本机 Apple Silicon 无影响。
  - 2.35 发布时有维护者建议等 2.35.1（含回归修复）再升级，见 https://discourse.nixos.org/t/nix-2-35-0-released/78914。这支持你们「24 小时等待期」的做法。
- **flakes**：上游至今仍是 experimental，没有稳定时间表。Determinate Nix 把 flakes 与新 CLI 当作稳定功能，默认开启，并给出稳定性承诺。
  - https://determinate.systems/blog/nix-flakes-explained/
  - https://determinate.systems/products/nix/
  - 此外 2026 年 7 月有文章认为 flakes 自 2021 年 11 月起事实上已稳定（出自上一条搜索结果，原文我没打开）。
- **Determinate Nix**：上游的下游发行版，LGPL-2.1，持续 rebase；另有 Determinate Nixd 守护进程。仅跑它的 CLI 不被官方支持，SLA 只给付费客户。
  - https://github.com/DeterminateSystems/nix-src
  - 它的 macOS 安装方式是图形安装包。
- **与 nix-darwin 的关系**：Determinate 自己管 Nix 安装、daemon 和 `/etc/nix/nix.conf`。用它时要设 `nix.enable = false`，或改用其官方模块 `determinateNix.enable = true`。
  - https://docs.determinate.systems/guides/nix-darwin/
  - nix-darwin 维护者在 2025 年 11 月的 issue 里明确推荐上游 Nix，并打算撤掉对 Determinate 安装器的推荐。这是社区的真实分歧：https://github.com/nix-darwin/nix-darwin/issues/1632
- **nix-homebrew**（zhaofengli）：只安装并锁定 Homebrew 本身，可声明 tap，不管 formula 与 cask。包由 nix-darwin 的 `homebrew.*` 管。
  - https://github.com/zhaofengli/nix-homebrew
  - 页面没写发布与维护日期，也没写对 Homebrew 7 的兼容范围，这两项未证实。
  - 非官方 tap 需要显式 trust，一篇 2026 年的博客说 Homebrew 6 的 tap trust 曾让 `brew bundle` 整次切换失败：https://simojoki.dev/blogs/2026-04-18-setting-up-nix-darwin-2026
- **macOS 沙箱**：Nix 在 macOS 上默认不开构建沙箱（NixOS Wiki 的说法，可能过时），要在 `nix.conf` 里设 `sandbox = true`，且有兼容代价。
  - https://nixos.wiki/wiki/Nix_package_manager
  - https://ryantm.github.io/nixpkgs/stdenv/platform-notes/
  - nixpkgs 默认的 macOS SDK 最低是 14，较新的 SDK 按包添加。
- **二进制缓存与可复现性**：cache.nixos.org 靠签名与哈希分发预构建物。NixOS 最小 ISO 的构建依赖闭包可复现率是 96.59%，运行时闭包 99.48%，这是 2025-02-09 的报告，已近两年，未找到 2026 年的数字：https://reproducible.nixos.org/nixos-iso-minimal-r13y/
- **未查到**：home-manager 的 2026 年现状；nixpkgs 的包数与 cask 覆盖率。我没有读到一手页面，所以不给数字。

**3. 流行说法的夸大与误传**

- 「Nix 完全可复现」：它保证的是在输入固定下构建过程受约束，不是比特级一致。最小 ISO 构建依赖闭包也只有 96.59%。可复现的前提还包括 flake.lock 锁住输入，以及能拿到固定输入的源（上游下架就会失败，有 cache 才能躲过）。
- 「flake 已稳定」：上游没有，Determinate 通过自己的承诺把它当稳定功能；这是厂商立场，不是上游状态。两种说法要分开讲。
- 「Nix 能取代一切包管理器」：它取代不了 mas 与 App Store 的 21 个应用，也难以取代 cask 对 GUI App 的安装与签名处理。我判断很可能如此，依据是 nix-homebrew 自己只管 Homebrew 本体，包仍交给 Homebrew。
- 「Nix 回滚万能」：回滚的是 profile 与 generation 里的链接，不回滚用户数据、LaunchAgent 之外的系统状态，也不回滚 macOS 本身。
- 「声明式配置一次写好」：nix-darwin 与 Homebrew 的 cleanup 选项（`zap` 会卸载未列入的包）若设错，会删掉现有软件。

**4. 本机落点**

- **适合接管**：209 个 brew leaves 里的 CLI 与开发工具、uv 的 28 个工具、npm 与 pnpm 的全局包、mise 的 2 项、go 的 1 个。这是下游仓库的构建与 CI 最需要「同一份锁、同一份工具链」的部分。~/.local/bin 的 78 个入口里，由这些工具产生的一部分也随之归位。
- **不该由它管**：80 个 cask、21 个 mas 应用与手工装的 5 个 App、23 个 LaunchAgent（可由 nix-darwin 或 home-manager 声明，但与 Brew-first 和「一个工具一个属主」相冲，收益低）、本地模型、MCP 配置的 38 条（它们是配置数据，不是软件包）。
- **形态建议**：只在约 15 个自有仓库里加 flake 与 devShell，工具版本由 flake.lock 固定；全局层仍保持 Brew-first。这样不产生第二个全局属主。若要全局纳管，先验证 Nix 与现有 `agentic-workstation-notes` 里 Brewfile 清单的分工，否则会出现两份真相。

**5. 风险、代价、未证实**

- 代价：磁盘（`/nix/store` 与 GC）、学习成本、nixpkgs 滞后于 Homebrew 的某些包版本（未实测）。
- macOS 特有风险：沙箱默认关闭，构建不如 Linux 纯净；SDK 升级会让个别包在 nixpkgs 里暂时坏掉。
- 与你的治理冲突：Brew-first、24 小时等待期与「一个工具一个属主」，要求 Nix 与 Homebrew 的边界按「谁属主」写成一份文件，否则违反「一个属主」。
- 我与主流意见相反的一点：主流常说「上了 Nix 就该全盘接管」。我的判断是不该，本机这种 GUI App、mas 与 LaunchAgent 占比高的机器，全盘接管的成本很可能高于收益。
- **未证实**：nix-homebrew 对 Homebrew 7.0.21 的兼容；home-manager 2026 年状态；nixpkgs 包数与 cask 覆盖；Determinate 与上游在 Apple Silicon 上的实测差异（我没有在本机试过，也没有被允许安装）；2.36 的具体回归情况（只读到公告，没读完整发布说明）。

Sources:
- https://nix.dev/manual/nix/2.35/release-notes/rl-2.35.html
- https://discourse.nixos.org/t/nix-2-36-0-released/81345
- https://docs.determinate.systems/guides/nix-darwin/
- https://github.com/DeterminateSystems/nix-src
- https://github.com/zhaofengli/nix-homebrew
- https://reproducible.nixos.org/nixos-iso-minimal-r13y/

跳过或未核对：nixpkgs/home-manager 一手数据，以及任何本机实测。
