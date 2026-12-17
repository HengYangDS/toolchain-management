# toolchain-management

主机工具链管理的承载仓库：期望态清单、生成与对账工具、调研、裁决、规划与一页 HTML。

- `docs/research-2026-12-17.md` — 调研全文
- `docs/decision-2026-12-17.md` — 主席裁决与第一步落地记录
- `docs/plan-2026-12-17.md` — 后续规划（理想终态、阶段与验收）
- `docs/committee/2026-12-17/` — 六位委员与红队的独立评审原稿（存档，不格式化）
- `explainer/nix-toolchain.html` — 一页 HTML（源稿 `explainer/nix-toolchain.md`）

状态：owner 16:00:28 采纳「一份清单 → 各渠道声明 → 只读对账」第一步（D-188），Nix 采用决定暂缓。第一步已由 notes 会话在 `~/projects/agentic-workstation-notes` 落地并推送（`41aa97a`、`116d570`、`628bec4`、`d47ebf8`；`reconcile` 9 个渠道一致）。owner 21:14:52 定下方向：把工具链管理相关内容集中到本仓库；迁移步骤见 `docs/plan-2026-12-17.md` 阶段 2，尚未开始。迁移完成前，清单、脚本与清点仍住在 notes 仓库，由 notes 会话维护；本仓库不改主机。
