# 专家 D：供应链安全与治理（2026-12-17）

> 委员会成员 D 的独立评审原稿。只读研究，未在本机实测。

**1. 结论**

从供应链安全与治理看，Nix 的收益（锁定输入、签名缓存、SBOM/provenance 工具）都是真的，但新增的是一整套信任体系和第二个包属主，与本机「一个工具一个属主、Brew-first、勿增实体」冲突。我判断本机不应上 Nix 做统一纳管，最多只在某个构建仓库内试用 devShell；这条判断没有在本机实测。

**2. 关键事实与证据**

- **输入固定**：flake.lock 是 JSON，每个输入记录 `locked` 中的 rev、lastModified 和 narHash（源码树 NAR 序列化的哈希）。锁定是传递的，有现成 lock 时不读依赖自己的 lock。
  https://nix.dev/manual/nix/stable/command-ref/new-cli/nix3-flake.html
- **缓存签名**：`require-sigs` 默认 true，`trusted-public-keys` 默认只信 `cache.nixos.org-1:6NCH…`，`trusted-users` 默认 root。
  https://nix.dev/manual/nix/stable/command-ref/conf-file.html
  官方博客称 Hydra 对成功构建签名后上传，narinfo 带签名。
  https://nixos.org/blog/stories/2026/nix-binary-cache/
  博客未写签名密钥保管和轮换，这两点未证实。
- **可复现程度**：最小 ISO 在 2023-10 被独立 bit 级重建成功。
  https://discourse.nixos.org/t/nixos-reproducible-builds-minimal-installation-iso-successfully-independently-rebuilt/34756
  GNOME ISO 在 2024-04 是 95.18% 路径可复现（Lobsters 转引，二手）。没有找到官方的全 nixpkgs 可复现率。内容寻址 derivation 仍是实验特性，2025-05 有基金项目在稳定它。
- **审核与合并**：任何人可评审，committer 合并，r-ryantm 机器人自动升级，merge-bot 仅限 `pkgs/by-name` 且调用者须是该包 maintainer。安全修复先进 master，大量重建的进 staging。
  https://github.com/NixOS/nixpkgs/blob/master/CONTRIBUTING.md
  这是「人审为主、机器人辅助」，没有 Homebrew 那种统一的 CI 加签名流水线。
- **漏洞响应**：nixpkgs 有 security tracker，把 CVE 匹配到包，再开 issue 通知 maintainer。
  https://github.com/NixOS/nix-security-tracker
  2024 年的交付晚了 4 个月（二手摘要）。`meta.knownVulnerabilities` 只记确认的真阳性。没有查到具体响应时间数据，未证实。
- **SBOM 与 provenance**：靠第三方 sbomnix，输出 CycloneDX/SPDX，也能生成 SLSA v1.0 provenance。OSV 不支持 Nix 生态，vulnix 基于 NVD 启发式匹配，误报多。
  https://github.com/tiiuae/sbomnix
- **对比本机**：Homebrew core 的 bottle 带 Sigstore 构建 provenance attestation，可由 brew 验证（https://docs.brew.sh/Bottles）。uv/PyPI、npm lock 和 GHSA 是各生态原生。supply-census 的 24 小时闸是本机自己的时间缓冲。Nix 的 narHash 保证「拿到的就是锁定的内容」，但不保证「源头可信」。

**3. 新增信任点**

- **cache.nixos.org**：narHash 和签名只证明产物来自持有该私钥的 Hydra，不证明构建可复现。除非本机自己重建，否则这个密钥就是单点信任。
- **额外缓存**（如 cachix、私有源）：加一把公钥就加一个信任根。`trusted-users` 不能随意放宽，因为它可以绕过签名校验。
- **unfree 与 insecure**：需要显式 allow 配置，是治理上要审计的新开关。
- **缺维护包**：nixpkgs 有过期包，tracker 只管通知，不保证有人修（2026-07 的 Discourse 帖子在讨论这个问题，内容未读）。
- **channel 漂移**：用 channel 而不是 flake.lock 时，同一份配置在不同时间解析出不同版本。
- **锁定后的安全更新**：锁住的版本不会自动拿到修复。必须有人 `nix flake update`，再审 lock 差异。这与 Homebrew「升级即最新」的模型正好相反，需要补一套更新节奏。

**4. 与本机治理的契合与冲突**

- **24 小时等待期（C-6）**：能契合。lock 更新本身就是一次显式提交，可以挂到现有闸上。但 supply-census 要新增 Nix 解析，成本不低。
- **一个属主**：冲突。Nix 与 Homebrew 在同一台机器上会同时拥有 git、jq 等工具，除非把 Homebrew 的 226 个 formula 全部迁走，而 80 个 cask 和 92 个 /Applications 不在 Nix 管理范围内。
- **D-50（一个会话改主机 Homebrew）**：Nix 的 store 要有 `/nix` 卷，用的是 daemon，属于新的主机级变更点，需要再指定一个属主。
- **Brew-first**：明确冲突。该规则要求先查 Homebrew，Nix 只能走「已验证缺口」这条例外。
- **host 排队**：Nix 本地构建属于重活，要走 ETHOS 票，规则不用改。
- **可回退与审计**：能契合，generation 回滚和 lock 的 git diff 都是强项。

**5. 风险、代价、未证实**

- **与主流意见相反处**：主流声音说 Nix 能「统一纳管并保证可复现」。我认为在本机这个场景里，它的主要价值是构建环境的可复现，不是供应链安全本身，而且新增的信任面大于 Homebrew attestation 带来的收益。
- 代价是学习曲线、macOS 上 `/nix` 卷与系统升级的兼容、第二套漏洞扫描工具链。
- **未证实**：签名密钥的保管与轮换、nixpkgs 对高危 CVE 的实际响应时间、nixpkgs 全量可复现率、macOS 上 nix-darwin 与 Homebrew 共存的实际表现，以及 Nix 当前最新稳定版本号（本次没有查）。

我跳过了 Nix 手册中 `nix flake update --update-input` 语义的核对（文档页没写），也没有读本机的 supply-chain.md，所以第 4 节的契合判断来自你给的背景，没有对照仓库实际内容。
