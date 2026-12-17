# toolchain-management

「Nix 与本机工具链统一纳管」这一主题的承载仓库：调研、专家委员会评审、裁决、一页 HTML 解释。

- `explainer/nix-toolchain.html` — 一页 HTML（源稿 `explainer/nix-toolchain.md`）
- `docs/research-2026-12-17.md` — 调研全文
- `docs/decision-2026-12-17.md` — 主席裁决与下一步
- `docs/committee/2026-12-17/` — 六位委员与红队的独立评审原稿

状态：owner 已确认（2026-12-17 16:00:28）：执行第一步「一份清单 → 各渠道声明 → 只读对账」，落在 notes 仓库（notes 会话）。第一步已由 notes 会话提交（`41aa97a`，2026-12-17 17:03:31）；owner 17:09:12 决定把 22 项「装了没声明」的软件写进 tools.toml，17:19:13 说「提交吧」；22 项已提交（notes 仓库 `116d570`，2026-12-17 17:25:34），`reconcile` 9 个渠道一致；`rust`（连同 `hyperframes`）已提交（`628bec4`，19:32:48）；`whisper.cpp` 19:55 装入，20:06 提交（`d47ebf8`）；`reconcile` 9 个渠道一致。Nix 采用决定（devShell 试点、nix-darwin dry-run）暂缓。本仓库不改主机；主机软件清点与各渠道声明仍归 `~/projects/agentic-workstation-notes`（notes 会话）。
