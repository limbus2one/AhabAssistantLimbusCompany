# AGENTS.md — 已落地 Agent Notes（`implemented/`）

本目录存放已合入本 Fork 并生效的设计决策，遵循根目录 [AGENTS.md](../../../AGENTS.md)、[文档规范](../../../docs/AGENTS.md) 与 [Agent Notes 格式契约](../README.md)。

## 保持与已交付代码同步

- 头部固定为 `# Agent Note: <标题>` 与 `Status: implemented`。
- 必须包含 `## Problem`、`## Decision`、`## Alternatives considered` 与 `## Consequences`，禁止保留 `## Proposal`、`## Plan`、`## Migration plan` 或 `## Acceptance criteria`。
- 当代码移动文件、重命名符号或调整默认参数时，在同一提交内原地更新本目录下的事实描述，不额外追加“变更历史”小节（时间线记在 [docs/fork-changelog.md](../../../docs/fork-changelog.md)）。
- 仅更新事实落地细节，不得将原决策改写成相反结论；推翻决策需新建 Agent Note 并互相建立相对链接。
