# AGENTS.md

本仓库为 AhabAssistantLimbusCompany 的个人 Fork（`limbus2one/AhabAssistantLimbusCompany`，上游为 `KIYI671/AhabAssistantLimbusCompany`）。在修改代码前先核对 [架构边界与不变量](docs/dev/architecture.md) 与 [测试指南](docs/dev/testing.md)，编写文档与留档遵循 [文档规范](docs/AGENTS.md)；面向用户的说明与历史开发文档见 [assets/doc](assets/doc/zh/develop_guide.md)。

## 运行环境与常用命令

本地 Conda 交互调试使用 `conda activate aalc`；打包与 CI 一致检查使用 `uv` 锁定的依赖环境：

```powershell
uv run --frozen python scripts/check_ruff.py
uv run --frozen python scripts/verify_agent_notes.py
uv run --frozen python scripts/verify_doc_budgets.py
uv run --frozen pytest -ra
```

无桌面显示环境下运行 Qt 测试前设置 `$env:QT_QPA_PLATFORM = "offscreen"`。

## 仓库目录与权威归属

```text
app/            PySide6 界面、窗口、QThread 与翻译桥接（唯一允许导入 Qt 的业务目录）
tasks/          日常、镜牢、小工具等无界面自动化任务逻辑
module/         配置、日志、截图输入、OCR、资源同步与更新检查
utils/          无界面通用工具
tests/          pytest 回归、分层边界、UI 规范与文档门禁测试
scripts/        构建、翻译、lint 与文档留档校验脚本
docs/           工程文档、故障复盘与 Fork 改动台账（见 docs/AGENTS.md）
.agents/notes/  生命周期决策留档（见 .agents/notes/README.md）
assets/doc/     用户使用指南与开发说明文档
```

## 核心约束

- **遵守分层边界。** `tasks/`、`module/`、`utils/` 禁止导入 `app/`、`PySide6` 或 `qfluentwidgets`；`app/common/theme.py` 禁止反向依赖业务模块，详见 [架构边界与不变量](docs/dev/architecture.md)。
- **禁止无故格式化既有代码。** 只修改与当前任务直接相关的代码行，不调整无关代码的格式。
- **白名单只减不增。** 严禁向 `scripts/check_ruff.py` 与 `tests/test_ui_conventions.py` 的历史白名单追加新违规项。
- **真实依赖优先。** 单元测试默认使用 `tmp_path` 与真实模块，不把 `monkeypatch` 或 mock 作为默认手段，详见 [测试指南](docs/dev/testing.md)。

## 改动历史留档（强制）

本 Fork 遵循 DeepSeek Harness 同款的“任何改动必留档、事实唯一归属”原则，提交前必须同步更新对应留档：

1. **全量改动台账（每次必记）。** 任何进入本 Fork 的改动——包括功能/修复、上游 `upstream/main` 同步合并、冲突解决原则、配置或打包发版——必须在同一次提交中向 [docs/fork-changelog.md](docs/fork-changelog.md) 顶部追加一条结构化记录。
2. **生命周期决策留档（Agent Notes）。** 凡涉及新功能、缺陷根因修复、架构调整、流程或测试策略变更，必须在同一次提交中创建或原地更新 [.agents/notes/](.agents/notes/README.md) 下的对应记录，明确记录决策、放弃的备选方案与验证依据；提案落地时将其从 `proposed/` 迁入 `implemented/` 并改写为现在时态。
3. **故障与实机踩坑复盘。** 卡死、误识别、构建事故等排查过程与时间线统一沉淀在 [docs/postmortem/](docs/postmortem/README.md)，并在对应 Agent Note 中以相对链接引用，不把排查流水账散落到架构文档或代码注释中。

## 上游同步原则

- 优先保持与 `upstream/main` 一致的目录与分层结构，便于持续合并上游更新。
- 每次同步上游产生合并冲突时，必须在 [docs/fork-changelog.md](docs/fork-changelog.md) 记录冲突文件与取舍原则，并跑完上述 4 项校验命令后再推送 `origin/main`。
