# Postmortem: Conda 环境多余依赖导致 PyInstaller 打包膨胀

日期：2027-01-03
影响范围：本机 PyInstaller 打包流程（`scripts/build.py`）与桌面端 OneDrive 同步目录
关联留档：[Fork 改动历史](../fork-changelog.md)

## 现象与影响

在本地 `aalc` Conda 环境中运行 `python ./scripts/build.py --version V1.6.3-beta.56` 时，PyInstaller 分析阶段耗时超过 5 分钟仍未完成，且日志显示正在收集 `torchvision` 及其依赖。若继续打包，将把多 GB 级 `torch`/`torchvision` 运行时打入 `dist/AALC/_internal`，远超原有桌面端 `262.1 MB` 的正常体积，并拖慢 OneDrive 桌面同步。

## 时间线与证据

1. 使用 `conda activate aalc` 直接运行 `scripts/build.py`，PyInstaller 在 285 秒处输出 `Processing standard module hook 'hook-torchvision.py'`。
2. 检查现有桌面端目录 `AALC/_internal`：不含 `torch` 目录，总体积为 `262.1 MB`。
3. 检查项目 CI 流程 `.github/workflows/reusable-build.yml`：正式打包均通过 `uv sync --frozen` 创建隔离 `.venv` 后再执行 `uv run python ./scripts/build.py`。
4. 终止 Conda 构建并改用 `uv sync --frozen` + `uv run python ./scripts/build.py --version V1.6.3-beta.56`，成功完成全量打包，`_internal` 体积收敛至 `244.2 MB`。

## 根因分析

本地开发用 `aalc` Conda 环境同时承载实验性视觉/模型工具（含 `torch`、`torchvision`），而 `main.spec` 未排除 `torch` 生态；PyInstaller 扫描环境依赖图时会把可达的可选第三方包一并打入发行包。

## 处置与防复发措施

- 以后所有发行与桌面端替换打包一律在隔离环境执行 `uv sync --frozen` 后运行 `uv run --frozen python ./scripts/build.py --version <tag>`，禁止直接使用混装实验包的 Conda 环境出包。
- 已将 `uv` 锁定环境检查命令写入根目录 [AGENTS.md](../../AGENTS.md) 与 [docs/fork-changelog.md](../fork-changelog.md)。
