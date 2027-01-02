# Agent Note: Fork 改动历史留档与文档校验门禁体系

Status: implemented

## Problem

本 Fork 在持续同步上游 `KIYI671/AhabAssistantLimbusCompany` 的同时，并行维护多个尚未合入上游的特性分支与本地桌面构建产物。缺乏统一留档机制时，合并冲突的取舍原则、为何采用某项策略、哪些备选方案已被证伪以及桌面端当前打包基线都容易淹没在零散的提交日志与聊天记录中，导致后续同步上游或跨会话协作时反复返工。

## Decision

本 Fork 引入对标 DeepSeek Harness（`deepseek-ai/deepseek-harness`）的工程留档与机械校验体系，同时保持现有业务代码目录与分层结构与上游一致：

- **分层权威文档**：在根目录 [AGENTS.md](../../../../AGENTS.md) 放置精简常驻指令，在 [docs/AGENTS.md](../../../../docs/AGENTS.md) 定义“每个事实唯一归属”的分层契约、反注水清单与字数预算制度。
- **生命周期决策留档**：在 [.agents/notes/](../../README.md) 建立 `proposed/`、`implemented/`、`rejected/`、`archived/` 四态目录与 6 个封闭分类，并配齐各子目录 `AGENTS.md`。
- **全量改动台账与故障复盘**：在 [docs/fork-changelog.md](../../../../docs/fork-changelog.md) 记录本 Fork 的每次实质改动、上游同步、冲突解决原则与桌面发版；在 [docs/postmortem/README.md](../../../../docs/postmortem/README.md) 集中沉淀排障时间线与现场证据。
- **机械校验门禁**：新增 [scripts/verify_agent_notes.py](../../../../scripts/verify_agent_notes.py)、[scripts/verify_doc_budgets.py](../../../../scripts/verify_doc_budgets.py) 与 [scripts/doc_budgets_manifest.json](../../../../scripts/doc_budgets_manifest.json)，并通过 [tests/test_agent_notes_and_docs.py](../../../../tests/test_agent_notes_and_docs.py) 接入 `pytest`，自动拦截不合规范的留档头、生命周期失配、提案期禁词标题、缺失 `## Alternatives considered`、断链/带行号链接以及未登记或超预算的 `AGENTS.md`。
- **最小化 `.gitignore` 改动**：仅在 `.gitignore` 中解禁 `AGENTS.md` 与 `.agents/notes/`，保留 `.agents/` 下其余本地临时文件被忽略。

## Alternatives considered

- **将 AALC 运行时代码本身重构为类似 DeepSeek Harness 的微内核插件架构。** 虽然能获得运行时插件隔离，但会与上游 `KIYI671/AhabAssistantLimbusCompany` 产生结构性硬分叉，导致每次合并上游更新几乎全部冲突、维护成本剧增；本 Fork 当前核心诉求是“改动历史留档与架构约束”，因此保持上游运行时分层，只引入文档与门禁层。
- **采用中英双语成对留档（`.md` + `.zh.md`）与独立 `INDEX.md`。** AALC 现有开发文档（[docs/dev/architecture.md](../../../../docs/dev/architecture.md) 与 [docs/dev/testing.md](../../../../docs/dev/testing.md)）均为纯中文；强制双语配对会成倍增加单人维护负担，而集中式 `INDEX.md` 会制造无意义的合并冲突，因此统一采用中文正文 + 英文机器校验头标记，不设 `INDEX.md`。
- **仅靠人工自觉写 Markdown，不加自动化校验。** 缺少门禁时，文档很容易出现断链、`implemented/` 残留计划口吻、`AGENTS.md` 无限膨胀等问题，因此将校验脚本直接纳入 `pytest`。

## Consequences

- 任何新改动都能在 [docs/fork-changelog.md](../../../../docs/fork-changelog.md) 追溯完整历史，在 `.agents/notes/` 查到设计权衡与放弃方案，在 `docs/postmortem/` 查到踩坑证据。
- 每次提交新增了维护留档与同步 `doc_budgets_manifest.json` 的轻量成本，但由 `pytest` 自动兜底，避免文档腐化。
- 对上游已有文件的改动仅限 `.gitignore` 2 行，未来合并 `upstream/main` 几乎零冲突风险。

## Verification

- 通过 `uv run --frozen python scripts/verify_agent_notes.py`、`uv run --frozen python scripts/verify_doc_budgets.py`、`uv run --frozen python scripts/check_ruff.py` 与 `uv run --frozen pytest -ra` 全量验证（包含针对各类违规留档的 `tmp_path` 负例测试）。
