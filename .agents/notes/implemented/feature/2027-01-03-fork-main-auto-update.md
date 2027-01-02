# Agent Note: 自动更新源切换为 Fork 的 `main` 预发布通道

Status: implemented

## Problem

本 Fork 在 `main` 分支合入了尚未进入上游的功能（PR #1180 图式构筑一层速刷与 PR #1111 后台自动更新）并部署到本机桌面端。由于 `module/update/check_update.py` 原先默认指向 `KIYI671/AhabAssistantLimbusCompany`，且 `check_latest_update()` 会优先查询仅托管上游版本的 Mirror酱接口，一旦上游发布新预发布版，桌面端就会自动下载并覆盖掉本 Fork 的定制版本；同时 `.github/workflows/ci.yaml` 在 Fork 仓库上运行 `publish-prerelease` 后会无条件触发 `mirrorchyan_release.yml`，因缺少上游密钥而必然报错。

## Decision

将本 Fork 的自动更新通道整体指向 `limbus2one/AhabAssistantLimbusCompany` 的 GitHub Releases（由 `main` 分支 `CI Build` 自动产出预发布包）：

- 在 [check_update.py](../../../../module/update/check_update.py) 中新增 `UPSTREAM_REPO_OWNER = "KIYI671"`，将 `DEFAULT_REPO_OWNER` 改为 `"limbus2one"`。
- 当 `user != UPSTREAM_REPO_OWNER` 时，`check_latest_update()` 跳过 Mirror酱并直连对应仓库的 GitHub Releases API；`resolve_assets_download_url()` 同样跳过 Mirror酱并直接返回 GitHub 资产下载地址，彻底避免拉取到上游官方包。
- 在 [messagebox_custom.py](../../../../app/card/messagebox_custom.py) 中复用 `DEFAULT_REPO_OWNER` 与 `DEFAULT_REPO_NAME` 拼装更新弹窗的 Releases 跳转链接。
- 在 [ci.yaml](../../../../.github/workflows/ci.yaml) 中为 `Trigger MirrorChyan workflows` 步骤增加 `github.repository == 'KIYI671/AhabAssistantLimbusCompany'` 守卫，仅在上游仓触发 Mirror酱同步。
- 保留 `module/resource_sync/source.py` 指向 `KIYI671/AALCImageResources`，继续复用上游共享图片资源清单。

## Alternatives considered

- **仅在桌面端 `config.yaml` 中关闭 `check_update`。** 改动最小，但本 Fork 专门合入的后台自动更新能力会被完全闲置，每次 `main` 更新都需手动在本地重新打包和替换桌面目录。
- **只修改 `DEFAULT_REPO_OWNER = "limbus2one"` 而不绕过 Mirror酱。** 因为 `check_latest_update()` 原本无条件先请求 Mirror酱，仍会读到上游 `KIYI671` 的版本号，随后向 `limbus2one` 拼接不存在的资产 URL（导致 404），或在配置 Mirror酱更新源时直接下载上游包覆盖本 Fork，因此必须在非上游仓库路径显式跳过 Mirror酱。

## Consequences

- 本机桌面端开启预发布检测后，只会跟随 `limbus2one/AhabAssistantLimbusCompany` 的 GitHub Releases 自动下载并静默更新，不再被上游 `KIYI671` 发版意外覆盖。
- Fork 仓需保持 GitHub Releases 中的正式版基线与上游对齐（如 `V1.6.2`）并启用 `CI Build` 自动发布预发布包，以保证 `scripts/ci_version.py` 生成单调递增的 `V1.6.3-beta.*` 版本号。
- 以后向 `upstream/main` 提 PR 时，业务功能应从干净上游基线切出，不把 `DEFAULT_REPO_OWNER = "limbus2one"` 混入上游 PR。

## Verification

- 通过 [test_fork_update_source.py](../../../../tests/test_fork_update_source.py) 启动本机临时 `HTTPServer` 验证 `check_latest_update()` 直连 `limbus2one/AhabAssistantLimbusCompany` GitHub Releases 路径，并验证 `resolve_assets_download_url()` 直接返回 Fork 资产 URL。
- 通过 `scripts/check_ruff.py`、`scripts/verify_agent_notes.py`、`scripts/verify_doc_budgets.py` 与 `pytest -ra` 全量校验。
