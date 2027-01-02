from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_fork_auto_update_uses_fork_github_releases(tmp_path: Path) -> None:
    assets_config = tmp_path / "assets" / "config"
    shutil.copytree(REPO_ROOT / "assets" / "config", assets_config)
    (assets_config / "version.txt").write_text("V1.6.3-beta.1", encoding="utf-8")

    requested_paths: list[str] = []
    release_payload = [
        {
            "tag_name": "V9.9.9-beta.1",
            "body": "Fork prerelease test note",
            "assets": [
                {
                    "name": "AALC_V9.9.9-beta.1.7z",
                    "browser_download_url": (
                        "https://github.com/limbus2one/AhabAssistantLimbusCompany"
                        "/releases/download/V9.9.9-beta.1/AALC_V9.9.9-beta.1.7z"
                    ),
                }
            ],
        }
    ]

    class _Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            requested_paths.append(self.path)
            body = json.dumps(release_payload if self.path.endswith("/releases") else release_payload[0]).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            del format, args

    server = HTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base_url = f"http://127.0.0.1:{server.server_port}"
        probe = (
            "import json; "
            "from module.update.check_update import ("
            "DEFAULT_REPO_OWNER, DEFAULT_REPO_NAME, UpdateStatus, check_latest_update, resolve_assets_download_url"
            "); "
            f"res = check_latest_update(flag=False, github_api_base_url={base_url!r}); "
            "dl = resolve_assets_download_url(res.github_assets_url); "
            "print(json.dumps({"
            "'owner': DEFAULT_REPO_OWNER, "
            "'repo': DEFAULT_REPO_NAME, "
            "'available': res.status is UpdateStatus.UPDATE_AVAILABLE, "
            "'new_version': res.new_version, "
            "'assets_url': res.github_assets_url, "
            "'resolved_url': dl.url, "
            "'resolved_failed': dl.failed"
            "}))"
        )
        env = {**os.environ, "PYTHONPATH": str(REPO_ROOT)}
        proc = subprocess.run(
            [sys.executable, "-c", probe],
            cwd=tmp_path,
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
    finally:
        server.shutdown()
        server.server_close()

    data = json.loads(proc.stdout.strip().splitlines()[-1])
    assert data["owner"] == "limbus2one"
    assert data["available"] is True
    assert data["new_version"] == "V9.9.9-beta.1"
    assert data["resolved_failed"] is False
    assert data["resolved_url"] == data["assets_url"]
    assert requested_paths
    assert requested_paths[0].startswith("/repos/limbus2one/AhabAssistantLimbusCompany/releases")
