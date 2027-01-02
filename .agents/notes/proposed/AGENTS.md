# AGENTS.md — 提案期 Agent Notes（`proposed/`）

本目录存放尚未落地或部分落地的方案提案，遵循根目录 [AGENTS.md](../../../AGENTS.md)、[文档规范](../../../docs/AGENTS.md) 与 [Agent Notes 格式契约](../README.md)。

## 写作要求

- 头部固定为 `# Agent Note: <标题>` 与 `Status: proposed`。
- 必须包含 `## Problem`、`## Proposal`、`## Alternatives considered`、`## Acceptance criteria` 与 `## Risks`。
- 允许使用将来时态描述待实现计划、迁移步骤与未决问题。
- 方案全部交付后必须在同一提交内迁入 `../implemented/{class}/` 并改写为现在时态；若决定不实施则迁入 `../rejected/{class}/` 并写明否决原因。
