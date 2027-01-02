# 故障与实机踩坑复盘（Postmortems）

本目录是仓库中唯一允许保留事件时间线、现场日志与排障经过的文档层级（见 [文档规范](../AGENTS.md)）。凡涉及实机挂机卡死、识图误判、打包体积异常、自动更新失败或合并引入回归的问题，排查完毕后均在此留档，并在对应 [Agent Note](../../.agents/notes/README.md) 与 [Fork 改动历史](../fork-changelog.md) 中以相对链接引用。

## 命名规范

文件名采用 `YYYY-MM-DD-<topic>.md`（日期为事故首次确认日期），例如 `2027-01-03-conda-torch-pyinstaller-bloat.md`。

## 推荐结构

```markdown
# Postmortem: <标题>

日期：YYYY-MM-DD
影响范围：<模块 / 构建产物 / 运行场景>
关联留档：[对应 Agent Note 或改动记录](../../.agents/notes/implemented/...)

## 现象与影响

描述可观测症状、触发条件及影响面。

## 时间线与证据

按时间顺序记录关键日志、命令输出或实机截图结论。

## 根因分析

说明直接原因与底层触发机制。

## 处置与防复发措施

记录已落地的修复、门禁校验或流程约束。
```
