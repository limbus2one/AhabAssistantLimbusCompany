# Agent Notes（生命周期决策留档）

本目录完整对标 DeepSeek Harness 的 `.agents/notes/` 体系，用于记录影响本 Fork 代码库的设计提案与已落地决策——保存代码与常规文档无法承载的“为什么这样做”和“放弃了哪些方案”。全量改动清单见 [docs/fork-changelog.md](../../docs/fork-changelog.md)，文档分层规范见 [docs/AGENTS.md](../../docs/AGENTS.md)。

## 目录布局与命名

每篇 Agent Note 通过路径编码“生命周期 + 分类”两根轴线：`{lifecycle}/{class}/YYYY-MM-DD-topic-slug.md`。

- **生命周期目录（`lifecycle`）** 即文档当前状态，随状态演进在目录间迁移：
  - **`proposed/`**：实现前评审的方案提案；允许使用将来时态与验收清单，详见 [proposed/AGENTS.md](proposed/AGENTS.md)。
  - **`implemented/`**：已落地交付的决策；全文必须使用现在时态描述真实实现，并与代码演进保持同步，详见 [implemented/AGENTS.md](implemented/AGENTS.md)。
  - **`rejected/`**：经评估后否决的提案；冻结原提案内容以防后人重复踩坑，详见 [rejected/AGENTS.md](rejected/AGENTS.md)。
  - **`archived/`**：已完成且不再需要持续维护的只读历史封存区，详见 [archived/AGENTS.md](archived/AGENTS.md)。
- **分类目录（`class`）** 取自封闭集合，由 [scripts/verify_agent_notes.py](../../scripts/verify_agent_notes.py) 强校验。

文件名日期固定为该主题**首次提出日期**（以 Git 历史为准）。Agent Note 之间一律使用相对 Markdown 链接互相引用，不建立集中式 `INDEX.md`，避免无关改动在同一索引文件上频繁冲突。

## 分类集合（封闭）

| 分类 | 适用范围 |
|---|---|
| `feature` | 新增面向用户或自动化任务的能力 |
| `bug-fix` | 修复缺陷或弥补故障复盘暴露的边界漏洞 |
| `simplification` | 在不新增能力的前提下精简代码、逻辑或配置面 |
| `architecture` | 涉及运行时源码结构、模块边界与契约的架构决策 |
| `process` | 围绕代码仓的工程流程、留档规范、打包发布与校验门禁 |
| `testing` | 测试策略、校验夹具与回归验证基础设施 |

## 何时编写与更新

- 凡涉及上述 6 类实质性改动，必须在同一次提交/PR 中新增或原地更新对应的 Agent Note，并在 [docs/fork-changelog.md](../../docs/fork-changelog.md) 登记关联链接。
- 若已有 `implemented/` 记录拥有该决策，直接原地更新受影响的路径、符号或默认值，不重复新建同主题文档。
- 仅限纯机械修改、局部文案调整或常规上游合并同步可不单独新建 Agent Note，但仍必须在 [docs/fork-changelog.md](../../docs/fork-changelog.md) 留档。
- 禁止把既有 `implemented/` 记录改写成相反决策：推翻原决策时应新建 Agent Note 并互相链接；仅当旧决策被完全取代且不留存兼容路径时，方可整合其关键信息后归档或删除。

## 文件格式契约（机器校验）

所有活跃 Agent Note 必须符合以下统一格式，由 `uv run --frozen python scripts/verify_agent_notes.py` 与 `pytest` 自动拦截。

### 头部三行

每篇 Agent Note 前三行必须严格为：

```markdown
# Agent Note: <标题>

Status: <状态>
```

随后空一行。`Status:` 必须与所在生命周期目录严格一致：

- `proposed/` → `Status: proposed`
- `implemented/` → `Status: implemented`
- `rejected/` → `Status: rejected — <一句话否决原因>`
- `archived/` → `Status: implemented`，且紧接下一行写 `Archived: YYYY-MM-DD`

### 正文骨架

每篇活跃 Agent Note 正文必须以 `## Problem` 开头（仅陈述动机与问题，不夹带解法），随后按生命周期遵循固定章节名；具体技术细节章节可自由插入在必填章节之间。

#### `proposed/`

```markdown
## Problem
## Proposal
...自定义技术章节...
## Alternatives considered
## Acceptance criteria
## Risks
```

#### `implemented/`

```markdown
## Problem
## Decision
...自定义技术章节...
## Alternatives considered
## Consequences
```

`implemented/` 必须使用现在时态描述已交付事实；严禁残留 `## Proposal`、`## Plan`、`## Migration plan`、`## Acceptance criteria` 等提案期标题。允许补充现在时态的 `## Verification`、`## Testing`、`## Related` 章节。

#### `rejected/`

冻结原提案章节，仅要求头部契约、`## Problem` 开头、`## Proposal` 与 `## Alternatives considered`，否决结论写在 `Status:` 行。

### 强制章节：`## Alternatives considered`

每篇活跃 Agent Note 必须包含非空的 `## Alternatives considered` 章节，列出真实考虑过但放弃的备选方案及落选原因（每条以加粗小标题段落或 `### Why not ...` 子节展开），防止后人在不知情时反复推翻既有权衡。

## 生命周期流转规则

- **`proposed/` → `implemented/`**：在同一提交内迁移文件，将 `Status:` 改为 `implemented`，把 `## Proposal` 改写为现在时态的 `## Decision`，把 `## Acceptance criteria` 与 `## Risks` 吸收进 `## Consequences` 或 `## Verification`，并删除尚未落地的计划口吻。
- **`proposed/` → `rejected/`**：在同一提交内迁移文件，在 `Status:` 行补充 `— <原因>` 并冻结正文。
- **`implemented/` → `archived/`**：仅在决策已完整落地且不再指导后续演进时迁入 `archived/{class}/`，保留 `Status: implemented` 并在下一行追加 `Archived: YYYY-MM-DD`，同时修复或清理站内入链。
