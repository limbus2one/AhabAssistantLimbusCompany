from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_REL_PATH = Path("scripts/doc_budgets_manifest.json")

IGNORED_DIRS = frozenset(
    {
        ".git",
        ".venv",
        ".worktrees",
        "__pycache__",
        "build",
        "dist",
        "dist_release",
        "node_modules",
    }
)

# 每个 CJK 字符按 1 token 计，每个拉丁/数字词按 1 token 计，避免中英混排时空白分词失真。
TOKEN_RE = re.compile(r"[\u4e00-\u9fff]|[A-Za-z0-9_]+")


def count_doc_tokens(text: str) -> int:
    return len(TOKEN_RE.findall(text))


def discover_agents_files(root: Path = ROOT) -> list[str]:
    found: list[str] = []

    def _walk(directory: Path) -> None:
        for entry in sorted(directory.iterdir()):
            if entry.is_dir():
                if entry.name in IGNORED_DIRS:
                    continue
                _walk(entry)
            elif entry.is_file() and entry.name == "AGENTS.md":
                found.append(entry.relative_to(root).as_posix())

    _walk(root)
    return found


def validate_doc_budgets(root: Path = ROOT, manifest_path: Path | None = None) -> list[str]:
    errors: list[str] = []
    manifest_file = manifest_path or (root / MANIFEST_REL_PATH)
    if not manifest_file.is_file():
        return [f"缺少文档预算清单: {manifest_file}"]

    try:
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"无法解析文档预算清单 {manifest_file}: {exc}"]

    if not isinstance(manifest, dict):
        return ["文档预算清单根节点必须是 JSON 对象"]

    discovered = set(discover_agents_files(root))
    registered = set(manifest.keys())

    for missing in sorted(discovered - registered):
        errors.append(f"{missing}: 未在 scripts/doc_budgets_manifest.json 中登记字数预算")

    for stale in sorted(registered - discovered):
        errors.append(f"{stale}: 预算清单中登记的文件不存在，请清理过期条目")

    for rel in sorted(discovered & registered):
        entry = manifest[rel]
        if not isinstance(entry, dict):
            errors.append(f"{rel}: 预算条目必须是对象 {{'target': int, 'ceiling': int}}")
            continue
        target = entry.get("target")
        ceiling = entry.get("ceiling")
        if not isinstance(target, int) or not isinstance(ceiling, int) or target <= 0 or ceiling < target:
            errors.append(f"{rel}: 无效预算配置 target={target!r}, ceiling={ceiling!r}")
            continue
        actual = count_doc_tokens((root / rel).read_text(encoding="utf-8"))
        if actual > ceiling:
            errors.append(f"{rel}: token 数 {actual} 超出上限 ceiling={ceiling}（target={target}）")

    return errors


def run_check(root: Path = ROOT) -> int:
    errors = validate_doc_budgets(root)
    if errors:
        sys.stderr.write("AGENTS.md 字数预算校验失败:\n")
        for err in errors:
            sys.stderr.write(f"  - {err}\n")
        return 1
    sys.stdout.write("verify_doc_budgets passed.\n")
    return 0


def main() -> int:
    return run_check()


if __name__ == "__main__":
    raise SystemExit(main())
