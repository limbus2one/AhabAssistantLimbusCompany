# AGENTS.md — 文档体系与留档规范

本文件定义本 Fork 的文档分层、写作准则、字数预算与反注水审查标准，对标 DeepSeek Harness 的“每个事实唯一归属（One home per fact）”设计。决策留档的目录结构与机械校验规则见 [.agents/notes/README.md](../.agents/notes/README.md)。

## 文档分层契约（每个事实唯一归属）

每条事实只写在职责对应的层级中；其他位置只保留一句话摘要与相对链接，禁止复制粘贴全文。

| 层级 | 职责 | 禁止写入的内容 |
|---|---|---|
| 根目录 [AGENTS.md](../AGENTS.md) | 每次会话必读的常驻命令、目录入口与强制留档规则（每条 1–3 行） | 排查故事、长篇设计背景、与下级文档重复的细则 |
| 子目录 `AGENTS.md`（`docs/`、`.agents/notes/**`） | 仅针对该子树生效的局部规范 | 根目录已声明的全局规则 |
| [docs/dev/architecture.md](dev/architecture.md) 与 [docs/dev/testing.md](dev/testing.md) | 上游权威架构边界、跨层回调与测试准入门槛 | 历史变更流水、提案期计划、被放弃的备选方案 |
| [.agents/notes/](../.agents/notes/README.md) | 决策留档：记录背景、当前已落地决策、放弃的备选方案与后果 | 已落地记录中的迁移计划、待办清单或“应当/计划”等提案口吻 |
| [docs/fork-changelog.md](fork-changelog.md) | 本 Fork 的全量改动历史、上游同步记录、冲突解决原则与桌面发版记录 | 冗长的代码片段或重复的设计原理（应链接到对应 Agent Note） |
| [docs/postmortem/](postmortem/README.md) | 唯一允许记录故障时间线、现场日志与踩坑叙事的层级 | 替代架构规范或直接充当开发手册 |
| [assets/doc/](../assets/doc/zh/develop_guide.md) | 面向终端用户与普通开发者的使用、构建与翻译文档 | 内部 Fork 决策历史与审核流水 |

归属速查：每次改动与合并同步 → `docs/fork-changelog.md`；设计决策与备选方案权衡 → `.agents/notes/`；实机踩坑与事故时间线 → `docs/postmortem/`；模块分层与不变量 → `docs/dev/architecture.md`；全局常驻约束 → 根目录 `AGENTS.md`。

## 写作与链接规则

- **只写当前状态。** 除 [docs/fork-changelog.md](fork-changelog.md)、[docs/postmortem/](postmortem/README.md) 与 `.agents/notes/` 历史封存区外，文档一律用现在时态陈述当前生效的机制。
- **使用相对路径链接且不带行号。** 引用仓内文件时使用相对 Markdown 链接，禁止附带 `#L123` 等行号锚点（行号极易随提交漂移）。[verify_agent_notes.py](../scripts/verify_agent_notes.py) 会自动校验活跃留档文档中的本地链接有效性并拦截行号锚点。
- **代码注释只写契约，不写推导过程。** 注释记录前置条件、失败语义、时序与非显而易见的约束，不复述代码逻辑，也不保留评审对话历史；设计原因通过链接指向对应的 Agent Note。
- **用词直接具体。** 直接写出模块名、命令名、配置键或具体检查项，避免空泛修辞和过度加粗强调。

## `AGENTS.md` 字数预算门禁

[scripts/doc_budgets_manifest.json](../scripts/doc_budgets_manifest.json) 统一登记仓库内所有 `AGENTS.md` 的 `{target, ceiling}` token 预算（按中文字符 + 英文词计），由 [scripts/verify_doc_budgets.py](../scripts/verify_doc_budgets.py) 与 `pytest` 强制校验。未登记、超出上限或指向已删除文件的条目都会令检查失败。

预算告警时按以下顺序处理：

1. **搬迁**：把不属于当前层级的细则移回其归属文档，只留一行链接。
2. **精简**：压缩冗长表述，保留可执行约束。
3. **调限**：确需扩展篇幅时，在同一提交中更新 manifest 并说明原因，不在清单中盲目放宽上限。

## 反注水清单（The Slop Checklist）

审查任何文档或留档时逐项排查：

- **重复规则**：同一条约束在多处改写重述，应只保留一处权威归属并互相链接。
- **越层叙事**：在架构文档或常驻规范中混入排查时间线或旧版本历史。
- **状态标签腐化**：在正文或图表中写“已实现！”、“未来计划：……”等极易过时的状态标注。
- **手抄动态清单**：手工抄录本应由源码或脚本生成的完整文件/测试列表。
- **推理流水账**：保留实现过程中的试错独白或代码逐行翻译，而非最终契约与根因。
- **已落地文档残留提案口吻**：在 `.agents/notes/implemented/` 中出现 `## Proposal`、`## Plan`、`## Migration plan`、`## Acceptance criteria` 或将来时计划描述。
