# Agent Note: 后台自动下载与空闲自动安装更新器

Status: implemented

## Problem

原有更新流程需要用户手动点击确认弹窗才启动下载，下载完成后还需再次确认才拉起 `AALC Updater.exe`，导致挂机或定时任务场景下无法无感保持最新；同时更新器界面与主程序主题不统一，存在终端黑框和安装时机与正在运行脚本/资源同步冲突的风险。

## Decision

本 Fork 通过上游 PR #1111（源分支 `update`）将软件更新改为**后台静默下载、空闲时自动安装并重启，并由 PySide6 更新器提供与主程序一致的进度窗口**：

- 抽取 [aalc_window.py](../../../../app/widget/aalc_window.py) 中的 `AALCWindow` 作为主程序与独立更新器共用的无框主题窗口基类，保持标题栏高度、主题色与字体配置一致。
- 在 [my_app.py](../../../../app/my_app.py) 与 [update.py](../../../../app/workers/update.py) 中实现发现更新后直接后台下载，下载完成经 `_install_update` 轮询检查脚本运行状态、定时任务队列、资源同步协调器（[resource_sync_coordinator.py](../../../../app/resource_sync_coordinator.py) 的 `is_busy()`）、小工具窗口与模态框，确认完全空闲后才保存窗口位置并拉起更新器。
- 在 [main.py](../../../../main.py) 中支持非定时任务启动时优先安装已就绪的待装包，并在更新器运行期间拦截重复启动（放行 `--updated` 重启参数）；更新完成后首次启动通过 `pop_release_note_for_current_version()` 展示更新日志。
- 在 [updater.py](../../../../updater.py) 与 [updater.spec](../../../../updater.spec) 中复用 `AALCWindow` 绘制 5 阶段进度条窗口，支持新版本更新器自切换（`--apply-update`）及安全的增量更新清单路径校验。

## Alternatives considered

- **保留旧版纯控制台或零依赖 Win32 自绘更新窗口。** 虽然能减小 `AALC Updater.exe` 体积（约 8 MB 对比当前约 55 MB），但维护一套独立的 Win32 GDI/DPI/深浅色绘制代码复杂度高，且视觉与主程序的 Fluent 主题容易割裂，最终改为直接复用 `AALCWindow`。
- **下载完成后立即弹窗打断或强制重启。** 会中断正在进行的镜牢/图式构筑/定时任务或图片资源同步，甚至损坏写入中的资源目录，因此改为严格等待所有任务与协调器空闲后才触发安装。

## Consequences

- 用户无需二次确认即可在空闲时自动完成软件更新并在重启后查看更新日志；与定时任务队列及资源同步解耦，避免中途抢占退出。
- `AALC Updater.exe` 打包体积增大至约 55 MB（包含 PySide6/Fluent 运行时）。
- 同步上游 `upstream/main` 时，[my_app.py](../../../../app/my_app.py) 需注意保留上游在 `MainWindow.__init__` 中新增的 `install_fluent_tooltips(QApplication.instance())` 与标题栏左侧 `Spacing.XL` 间距，避免 `resource_sync_status_label` 的 `insertWidget(3, ...)` 错位或悬浮提示退化。

## Verification

- 合入 Fork `main` 解决 `app/my_app.py` 冲突后，通过 `scripts/check_ruff.py`、`pytest -ra`（40/40 通过）以及 `uv run --frozen python scripts/build.py` 完整打包出 `AALC.exe` 与 `AALC Updater.exe`。
