# toolchain-management

主机工具链管理仓库：期望态清单、生成与对账工具、清点、runbook、记录、调研与规划。它不改主机软件。

- `tools.toml` — 9 个渠道期望态的唯一事实源：taps、formulae、casks、mas、go、npm、uv、pnpm、mise
- `Brewfile`、`Brewfile.uv` — 由 `tools.toml` 生成（`python3.14 -I libexec/tools-manifest.py generate`）
- `libexec/tools-manifest.py` — 生成与只读对账（`reconcile`）；测试 `libexec/test_tools_manifest.py`
- `libexec/supply-census.py` — 四渠道可升级项只读清点与 24 小时年龄闸；测试 `libexec/test_supply_census.py`
- `inventory.md` — 主机软件清点：清单放不下的 MCP 服务器与实测记录
- `upgrade-runbook.md` — 升级流程、钉住项与踩过的坑
- `supply-chain.md` — 主机供应链按日记录
- `docs/` — 12-17 的调研、裁决、规划与委员会原稿（`docs/committee/` 不格式化）
- `explainer/nix-toolchain.html` — 一页 HTML（源稿 `explainer/nix-toolchain.md`）

检查：`just check`（prettier、单元测试、`generate --check`）；`just fix` 格式化 Markdown。

状态：2026-12-17 从 notes 仓库迁入（来源 commit `586d304`），notes 只留一行指向这里；宿主 `~/.local/libexec/agent/supply-census.py` 指向本仓库。Nix 采用决定暂缓（owner 12-17 16:00:28）。阶段 1–4 已完成（12-18 02:xx），收口之后的后续规划见 `docs/plan-2026-12-17.md` §7；仓库有私有 GitHub 远端 `HengYangDS/toolchain-management`（`origin`，12-18 建），备份另有 `git-bundles.sh` 的自包含 bundle（`~/.local/state/git-bundles/toolchain-management.bundle`）。
