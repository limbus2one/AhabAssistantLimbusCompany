# Fork 改动历史与上游同步台账

本文件记录本 Fork（`limbus2one/AhabAssistantLimbusCompany`）相对于上游（`KIYI671/AhabAssistantLimbusCompany`）的**全部改动历史、上游同步基线、合并冲突取舍原则与本机桌面发版记录**。每条改动按日期倒序追加在顶部；涉及决策背景与备选方案权衡的条目必须链接到对应的 [Agent Note](../.agents/notes/README.md)，故障排查经过链接到 [Postmortem](postmortem/README.md)。

## 当前 Fork 基线摘要

- **上游同步基线**：`upstream/main`（PR #1137 合入后，对应上游预发布 `V1.6.3-beta.56`）
- **当前合入的 Fork 特性分支**：
  - `feat/schemacraft-floor1-route`（PR #1180）— [图式构筑一层速刷寻路与识图优化](../.agents/notes/implemented/feature/2027-01-01-schemacraft-floor1-route.md)
  - `update`（PR #1111）— [后台自动下载与空闲自动安装更新器](../.agents/notes/implemented/feature/2026-12-16-background-auto-updater.md)
  - Fork 专属自动更新通道 — [自动更新源切换为 Fork 的 `main` 预发布通道](../.agents/notes/implemented/feature/2027-01-03-fork-main-auto-update.md)
- **本机桌面端版本**：跟随 `limbus2one/AhabAssistantLimbusCompany` 的 `main` 预发布通道（由本 Fork `main` 通过 `uv sync --frozen` 纯净环境打包替换）

---

## 变更记录

### 2027-01-03 — 自动更新源切换为跟随本 Fork `main`（`limbus2one/AhabAssistantLimbusCompany`）

- **类型**：`feature`
- **关联留档**：[自动更新源切换为 Fork 的 `main` 预发布通道](../.agents/notes/implemented/feature/2027-01-03-fork-main-auto-update.md)
- **改动范围**：[module/update/check_update.py](../module/update/check_update.py)、[app/card/messagebox_custom.py](../app/card/messagebox_custom.py)、[.github/workflows/ci.yaml](../.github/workflows/ci.yaml)、[tests/test_fork_update_source.py](../tests/test_fork_update_source.py)
- **变更要点**：
  1. 将 `DEFAULT_REPO_OWNER` 改为 `"limbus2one"`；当更新仓库非上游 `KIYI671` 时，`check_latest_update()` 与 `resolve_assets_download_url()` 跳过 Mirror酱并直连对应 GitHub Releases，防止被上游版本误覆盖或触发 404。
  2. 更新弹窗跳转 Releases 按钮复用 `DEFAULT_REPO_OWNER` / `DEFAULT_REPO_NAME`；CI 的 `Trigger MirrorChyan workflows` 仅在上游仓触发。
  3. 同步本机桌面端替换为包含本改动的新构建版本，并将 Fork 仓库正式版基线对齐上游 `V1.6.2` 以便 `CI Build` 生成 `V1.6.3-beta.*` 预发布包。
- **验证**：`scripts/check_ruff.py`、`scripts/verify_agent_notes.py`、`scripts/verify_doc_budgets.py`、`pytest -ra`（含本地 `HTTPServer` 真实请求验证）全部通过。

### 2027-01-03 — 上线 DeepSeek 同款改动历史留档与文档校验门禁体系

- **类型**：`process`
- **关联留档**：[Fork 改动历史留档与文档校验门禁体系](../.agents/notes/implemented/process/2027-01-03-fork-change-archive-architecture.md)
- **改动范围**：`.gitignore`、[AGENTS.md](../AGENTS.md)、[docs/AGENTS.md](AGENTS.md)、[.agents/notes/](../.agents/notes/README.md)、[docs/postmortem/README.md](postmortem/README.md)、[docs/fork-changelog.md](fork-changelog.md)、[scripts/verify_agent_notes.py](../scripts/verify_agent_notes.py)、[scripts/verify_doc_budgets.py](../scripts/verify_doc_budgets.py)、[scripts/doc_budgets_manifest.json](../scripts/doc_budgets_manifest.json)、[tests/test_agent_notes_and_docs.py](../tests/test_agent_notes_and_docs.py)
- **变更要点**：
  1. 在 `.gitignore` 解禁 `AGENTS.md` 与 `.agents/notes/`，落地分层 `AGENTS.md`、四态生命周期决策留档（`proposed`/`implemented`/`rejected`/`archived`）与 `docs/postmortem/` 复盘规范。
  2. 为本 Fork 已有改动补齐首批 3 份 `implemented/` Agent Note 与 1 份打包踩坑 Postmortem。
  3. 落地 Python 自动化门禁脚本并接入 `pytest`，自动校验留档头、章节骨架、必填 `## Alternatives considered`、本地相对链接（禁行号锚点）及 `AGENTS.md` 字数预算。
- **验证**：`scripts/check_ruff.py`、`scripts/verify_agent_notes.py`、`scripts/verify_doc_budgets.py`、`pytest -ra` 全部通过。

### 2027-01-03 — 本机桌面端 AALC 替换为 Fork `main` 打包版本

- **类型**：`release` / `process`
- **关联复盘**：[Conda 环境多余依赖导致 PyInstaller 打包膨胀](postmortem/2027-01-03-conda-torch-pyinstaller-bloat.md)
- **改动范围**：本机桌面目录 `AALC.exe`、`AALC Updater.exe`、`_internal/`、`assets/`、`i18n/myapp_en.qm`、`LICENSE`、`README.md`（完整保留 `config.yaml`、`config_backup/`、`logs/`、`theme_pack_weight/`、`theme_pack_list.yaml`、`aalc.txt`）
- **关键决定**：
  1. 打包必须使用 `uv sync --frozen` 锁定的独立 `.venv`，避免本地 `aalc` Conda 环境中的 `torch`/`torchvision` 被 PyInstaller 卷入（最终 `_internal` 体积控制在 `244.2 MB`）。
  2. 注入版本号 `V1.6.3-beta.56`（与上游当前最新预发布一致），既防止新合入的自动更新器立刻拉取上游同版本覆盖本机 Fork 构建，又保持 `is_current_version_latest` 为真以正常支持图片资源同步；清理了 `update_temp/` 内旧版更新器残留副本。
- **验证**：校验 `version.txt` 为 `V1.6.3-beta.56`、`i18n/myapp_en.qm`（654 条翻译）、图式构筑新增模板与用户配置文件均完整无损。

### 2027-01-02 — 同步 `upstream/main` 并合入 PR #1180 与 PR #1111

- **类型**：`upstream-sync` / `feature`
- **关联留档**：[图式构筑一层速刷寻路与识图优化](../.agents/notes/implemented/feature/2027-01-01-schemacraft-floor1-route.md)、[后台自动下载与空闲自动安装更新器](../.agents/notes/implemented/feature/2026-12-16-background-auto-updater.md)
- **改动范围**：`tasks/tools/schemacraft.py`、`tasks/tools/schemacraft_map.py`、图式构筑新增图片模板、`app/my_app.py`、`app/widget/aalc_window.py`、`app/workers/update.py`、`app/resource_sync_coordinator.py`、`app/announcement_board.py`、`main.py`、`module/system_actions.py`、`module/update/check_update.py`、`updater.py`、`updater.spec`、`i18n/myapp_en.ts`
- **冲突解决原则**：
  - 仅 [app/my_app.py](../app/my_app.py) 出现 1 处冲突（导入区与 `MainWindow.__init__`）。
  - 保留 `update` 分支引入的 `AALCWindow` 基类初始化与 `MessageBoxUpdate` 导入；同时保留 `upstream/main` 新增的 `install_fluent_tooltips(QApplication.instance())` 与标题栏左侧 `self.titleBar.hBoxLayout.insertSpacing(0, Spacing.XL)`，确保 `resource_sync_status_label` 的 `insertWidget(3, ...)` 位置与 Fluent 提示样式不回归；移除已被 `AALCWindow` 吸收的冗余导入以保持 `ruff` 清零。
- **验证**：`scripts/check_ruff.py` 通过，`pytest -ra` 40/40 通过，核心模块导入检查通过，已推送至 `origin/main`。
