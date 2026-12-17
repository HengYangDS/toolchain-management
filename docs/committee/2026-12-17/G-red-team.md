# 红队：反驳委员会共识（2026-12-17）

> 委员会红队成员的独立评审原稿。只读研究，未在本机实测。

**红队意见：Nix 统一纳管（2026-12-17，只读核实）**

**一、已核实的事实（一手来源，今天读取）**
1. nix-darwin 的 homebrew 模块能把 taps、brews、casks、masApps 写进同一份 Nix 声明（生成 Brewfile，激活时由 `brew bundle` 执行）。依据：https://nix-darwin.github.io/nix-darwin/manual/index.html。
   - 该模块明说不安装 Homebrew 本体。
   - `cleanup` 取值为 none（默认）、check、uninstall、zap。
   - check 发现 Brewfile 之外有已装包时，整次激活中止。
   - tap 有 `trusted` 选项（默认 false），对应 Homebrew 6.0.0 的 tap 信任要求。
2. masApps 删除限制属实。文档写明，从声明里删掉的 App Store 应用不会被自动卸载，即使 cleanup 设为 uninstall 或 zap，原文称这是 Homebrew Bundle 的限制。
3. nix-homebrew（https://github.com/zhaofengli/nix-homebrew）管 Homebrew 本体、版本 pin 和 taps。
   - 有 `trust` 选项，在激活时写入信任条目，从列表删项不会撤销信任，需手动 `brew untrust`。
   - `autoMigrate` 可接管现有安装。
   - 它的 README 没提 Homebrew 6 或 7 的兼容性。
4. nix-darwin README 写明「需要 Apple silicon 的 Mac」，Intel 最后支持 26.05。本机是 Apple Silicon，所以这条对本机不构成障碍。
5. Homebrew 7.0.21 于 12 月 11 日发布，是 Latest（https://github.com/Homebrew/brew/releases）。7.0.17 和 7.0.21 的更新日志里有 tap trust 相关修复，所以 tap trust 在 7.x 仍在变动。
6. 我没核实成：Nix 2.36.0 的发布日期（GitHub Releases 页是空的，Nix 只打 tag）；Homebrew 6.0.0 说明里 `HOMEBREW_REQUIRE_TAP_TRUST` 默认开的原文（那页只列了 7.0.12 到 7.0.21）；BTM、磁盘数字也没有新证据。

**二、共识的漏洞**
- **「Nix 只能接 CLI」说的是 nixpkgs，不是 Nix 声明层。** A、B、C 把两层混在一起了。按事实 1 和 3，nix-darwin 加 nix-homebrew 可以让 226 formula、80 cask、tap 信任和 Homebrew 本体 pin 都落进一份 flake，flake.lock 还能整体回滚。这正是 owner 要的单一声明。委员会自己的结论里已写「nix-darwin 的 homebrew 模块只是 brew bundle 外壳」，却又得出「CLI 才能接管」，前后不一致。
- **但这个外壳有实质限制。** 它不提供 formula 或 cask 的内容级 lock。Homebrew 的包版本仍在 brew 一侧漂移，flake.lock 回滚只能回滚 nix-darwin 配置和 nix-homebrew 里 pin 的 Homebrew 本体，不能回滚包。mas 删除不自动执行。所以「一次 lock 回滚」对 brew 层是夸大的，红队自己的论点也要受这条约束。
- **A+ 的问题。**
  - 它是自研生成器，新增一个属主，违背「勿增实体」，也没有世代回滚。
  - F 称 Nix 有约 80% 收益、成本约 10 倍，这是未测的数字，不能当依据。
  - 它也并非零成本：要写 tools.toml 的 schema、生成器和 diff，须持续维护。现有 Brewfile 本身已是声明，缺的主要是对账。
- **代价估计偏旧或偏重。**
  - E 的 store 20–31 GB、BTM、zshrc 问题都来自旧帖，没有 Darwin 27 的当期证据。
  - 全迁 15–25 个会话是 C 的估计，没有对照基线。
  - 收益被低估：15 个仓库的 devShell 和 CI 可复现，是与本机 brew 完全独立的价值，试点代价小。
- **D 的供应链论点对 Nix 偏严。** narHash 与 cache 单点信任的问题，Homebrew 同样有：bottle 校验靠 GitHub 和 tap 信任，同样「靠人更新」。D 拿 Nix 单独比，没拿 Homebrew 现状做对照。

**三、反方最强主张（如果委员会错了）**
正确结论应该是：用 nix-darwin + nix-homebrew 做**顶层声明**，Homebrew 保持后端，仅把 brew 层和 daemon、LaunchAgent 之类放进同一份 flake，nixpkgs 只接尚无 brew 对应物的 CLI。这与 B、C 所谓「第三个属主」相反：只要规定 Nix 管声明、Homebrew 管执行，包就只有一个安装属主，仍符合 Brew-first。

**四、什么证据会改变裁决**
- 在干净副本里 dry-run，`homebrew.onActivation.cleanup = "check"` 对本机 226/80/21 不报差异（用 `brew bundle` 对比），则声明层可行。
- 确认 nix-homebrew 与 Homebrew 7.0.x 的 trust 和 autoMigrate 当前能跑（其 README 没写，我没证实）。
- Darwin 27 上 Nix 安装和 nix-darwin 激活的实测，加一次完整卸载回退演练。
- 反向：若 `check` 对大量 tap 或 cask 报错，或 trust 逻辑与 Brew 7 冲突，则 A+ 胜出。

**五、我认同的共识**
- nixpkgs 管不了 .app，GUI、mas、LaunchAgent、手工 app、uv、npm、MCP、模型留在原属主（A、B、C）。
- 缺的是单一源和对账，不是更多包管理器（F）。
- 全盘接管（nix-darwin 管系统层）不值，上游 flakes 仍标 experimental（A）。
- 小范围试点代价低（A、C、D 都认）。

**六、建议主席采纳**
结论：不做全盘迁移，不先造 A+ 生成器；做一次**只读 dry-run**，验证「nix-homebrew + nix-darwin homebrew.* 的 `cleanup = check` 能否在本机零差异接管 Brewfile」，同时给 1–2 个仓库试 devShell，再据 dry-run 结果在「Nix 顶层声明」与「A+ 加 `census --diff`」之间裁决。

**未核实或未做：** Nix 2.36.0 发布日期、Homebrew 6 tap trust 默认值原文、Darwin 27 的 BTM 现状、nix-homebrew 对 Homebrew 7 的兼容；也没有在本机实测任何东西。
