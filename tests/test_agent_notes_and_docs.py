from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_script(name: str) -> ModuleType:
    script_path = REPO_ROOT / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_notes_mod = _load_script("verify_agent_notes")
_budgets_mod = _load_script("verify_doc_budgets")
validate_repository = _notes_mod.validate_repository
count_doc_tokens = _budgets_mod.count_doc_tokens
validate_doc_budgets = _budgets_mod.validate_doc_budgets


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_repo_agent_notes_and_links_valid() -> None:
    errors = validate_repository()
    assert not errors, "Agent Notes / 文档留档校验失败:\n" + "\n".join(errors)


def test_repo_doc_budgets_valid() -> None:
    errors = validate_doc_budgets()
    assert not errors, "AGENTS.md 字数预算校验失败:\n" + "\n".join(errors)


def test_verify_agent_notes_rejects_invalid_cases(tmp_path: Path) -> None:
    _write(
        tmp_path / ".agents/notes/implemented/feature/2027-01-03-bad-implemented.md",
        "# Agent Note: 非法已落地记录\n\n"
        "Status: implemented\n\n"
        "## Problem\n\n背景。\n\n"
        "## Proposal\n\n这里残留提案标题。\n\n"
        "## Decision\n\n落地结论。\n\n"
        "## Consequences\n\n影响。\n",
    )
    _write(
        tmp_path / ".agents/notes/proposed/process/2027-01-03-bad-link.md",
        "# Agent Note: 非法链接记录\n\n"
        "Status: implemented\n\n"
        "## Problem\n\n见 [坏链](../../../../missing.md) 与 [行号](../../../../AGENTS.md#L12)。\n\n"
        "## Proposal\n\n提案。\n\n"
        "## Alternatives considered\n\n- **备选**：不采用。\n\n"
        "## Acceptance criteria\n\n完成标准。\n\n"
        "## Risks\n\n风险。\n",
    )
    _write(
        tmp_path / ".agents/notes/archived/process/2027-01-03-missing-archive-date.md",
        "# Agent Note: 缺少封存日期\n\n"
        "Status: implemented\n\n"
        "## Problem\n\n历史。\n",
    )
    _write(tmp_path / "AGENTS.md", "# AGENTS\n")

    errors = validate_repository(tmp_path)
    joined = "\n".join(errors)
    assert "禁止保留提案期章节 '## Proposal'" in joined
    assert "缺少必填章节 '## Alternatives considered'" in joined
    assert "proposed/ 下的状态行必须为 'Status: proposed'" in joined
    assert "相对链接目标不存在" in joined
    assert "相对链接禁止包含行号锚点" in joined
    assert "Archived: YYYY-MM-DD" in joined


def test_verify_doc_budgets_rejects_unregistered_and_over_ceiling(tmp_path: Path) -> None:
    content = "# AGENTS\n\n" + "测试内容 " * 30
    _write(tmp_path / "AGENTS.md", content)
    _write(tmp_path / "docs/AGENTS.md", "# Subtree\n")
    tokens = count_doc_tokens(content)
    manifest = {
        "AGENTS.md": {"target": 5, "ceiling": tokens - 1},
    }
    _write(tmp_path / "scripts/doc_budgets_manifest.json", json.dumps(manifest))

    errors = validate_doc_budgets(tmp_path)
    joined = "\n".join(errors)
    assert "docs/AGENTS.md: 未在 scripts/doc_budgets_manifest.json 中登记字数预算" in joined
    assert "超出上限" in joined
