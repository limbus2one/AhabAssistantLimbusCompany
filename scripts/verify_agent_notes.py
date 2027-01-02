from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

LIFECYCLES = frozenset({"proposed", "implemented", "rejected", "archived"})
ACTIVE_LIFECYCLES = frozenset({"proposed", "implemented", "rejected"})
CLASSES = frozenset({"feature", "bug-fix", "simplification", "architecture", "process", "testing"})

NOTE_FILENAME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9][a-z0-9-]*\.md$")
ARCHIVED_LINE_RE = re.compile(r"^Archived: \d{4}-\d{2}-\d{2}$")
REJECTED_STATUS_RE = re.compile(r"^Status: rejected — \S.*$")
HEADING_H2_RE = re.compile(r"^##\s+(.+?)\s*$")
MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
LINE_ANCHOR_RE = re.compile(r"#L\d+(?:-L\d+)?$", re.IGNORECASE)

REQUIRED_SECTIONS: dict[str, tuple[str, ...]] = {
    "proposed": ("Problem", "Proposal", "Alternatives considered", "Acceptance criteria", "Risks"),
    "implemented": ("Problem", "Decision", "Alternatives considered", "Consequences"),
    "rejected": ("Problem", "Proposal", "Alternatives considered"),
}

FORBIDDEN_IMPLEMENTED_SECTIONS = frozenset({"Proposal", "Plan", "Migration plan", "Acceptance criteria"})


def _strip_code_fences(lines: list[str]) -> list[tuple[int, str]]:
    """返回非围栏代码块内的 (1-based 行号, 行内容)。"""
    result: list[tuple[int, str]] = []
    in_fence = False
    fence_marker = ""
    for idx, line in enumerate(lines, start=1):
        stripped = line.lstrip()
        if stripped.startswith(("```", "~~~")):
            marker = stripped[:3]
            if not in_fence:
                in_fence = True
                fence_marker = marker
            elif marker == fence_marker:
                in_fence = False
                fence_marker = ""
            continue
        if not in_fence:
            result.append((idx, line))
    return result


def _extract_h2_sections(lines: list[str]) -> list[tuple[str, list[str]]]:
    sections: list[tuple[str, list[str]]] = []
    current_name: str | None = None
    current_body: list[str] = []
    for _, line in _strip_code_fences(lines):
        match = HEADING_H2_RE.match(line)
        if match:
            if current_name is not None:
                sections.append((current_name, current_body))
            current_name = match.group(1)
            current_body = []
        elif current_name is not None:
            current_body.append(line)
    if current_name is not None:
        sections.append((current_name, current_body))
    return sections


def _check_relative_links(md_path: Path, root: Path) -> list[str]:
    errors: list[str] = []
    rel_file = md_path.relative_to(root).as_posix()
    lines = md_path.read_text(encoding="utf-8").splitlines()
    for lineno, line in _strip_code_fences(lines):
        for match in MD_LINK_RE.finditer(line):
            raw_target = match.group(1).strip()
            if not raw_target or raw_target.startswith(("#", "http://", "https://", "mailto:")):
                continue
            target_part = raw_target.split()[0].strip("<>")
            if LINE_ANCHOR_RE.search(target_part):
                errors.append(f"{rel_file}:{lineno}: 相对链接禁止包含行号锚点: {target_part}")
                continue
            path_only = target_part.split("#", 1)[0]
            if not path_only:
                continue
            resolved = (md_path.parent / path_only).resolve()
            try:
                resolved.relative_to(root.resolve())
            except ValueError:
                errors.append(f"{rel_file}:{lineno}: 相对链接越出仓库根目录: {target_part}")
                continue
            if not resolved.exists():
                errors.append(f"{rel_file}:{lineno}: 相对链接目标不存在: {target_part}")
    return errors


def _validate_note_file(note_path: Path, lifecycle: str, root: Path) -> list[str]:
    errors: list[str] = []
    rel = note_path.relative_to(root).as_posix()
    if not NOTE_FILENAME_RE.match(note_path.name):
        errors.append(f"{rel}: 文件名必须符合 YYYY-MM-DD-topic-slug.md（小写字母/数字/连字符）")

    lines = note_path.read_text(encoding="utf-8").splitlines()
    if len(lines) < 5:
        errors.append(f"{rel}: 内容过短，缺少标准头部与正文骨架")
        return errors

    if not lines[0].startswith("# Agent Note: ") or not lines[0][len("# Agent Note: "):].strip():
        errors.append(f"{rel}:1: 第一行必须为 '# Agent Note: <标题>'")
    if lines[1] != "":
        errors.append(f"{rel}:2: 标题与 Status 行之间必须为一个空行")

    status_line = lines[2]
    if lifecycle == "proposed":
        if status_line != "Status: proposed":
            errors.append(f"{rel}:3: proposed/ 下的状态行必须为 'Status: proposed'")
        if lines[3] != "":
            errors.append(f"{rel}:4: Status 行后必须为一个空行")
    elif lifecycle == "implemented":
        if status_line != "Status: implemented":
            errors.append(f"{rel}:3: implemented/ 下的状态行必须为 'Status: implemented'")
        if lines[3] != "":
            errors.append(f"{rel}:4: Status 行后必须为一个空行")
    elif lifecycle == "rejected":
        if not REJECTED_STATUS_RE.match(status_line):
            errors.append(f"{rel}:3: rejected/ 下的状态行必须为 'Status: rejected — <一句话原因>'")
        if lines[3] != "":
            errors.append(f"{rel}:4: Status 行后必须为一个空行")
    elif lifecycle == "archived":
        if status_line != "Status: implemented":
            errors.append(f"{rel}:3: archived/ 下的状态行必须保留 'Status: implemented'")
        if not ARCHIVED_LINE_RE.match(lines[3]):
            errors.append(f"{rel}:4: archived/ 下必须在第 4 行注明 'Archived: YYYY-MM-DD'")
        if lines[4] != "":
            errors.append(f"{rel}:5: Archived 行后必须为一个空行")
        return errors

    sections = _extract_h2_sections(lines)
    if not sections:
        errors.append(f"{rel}: 缺少二级章节骨架（必须以 '## Problem' 开头）")
        return errors

    names = [name for name, _ in sections]
    if names[0] != "Problem":
        errors.append(f"{rel}: 正文第一个二级章节必须为 '## Problem'，当前为 '## {names[0]}'")

    name_set = set(names)
    for req in REQUIRED_SECTIONS[lifecycle]:
        if req not in name_set:
            errors.append(f"{rel}: {lifecycle}/ 缺少必填章节 '## {req}'")

    if lifecycle == "implemented":
        for forbidden in sorted(name_set & FORBIDDEN_IMPLEMENTED_SECTIONS):
            errors.append(f"{rel}: implemented/ 禁止保留提案期章节 '## {forbidden}'")

    for sec_name, body in sections:
        if sec_name == "Alternatives considered":
            if not any(line.strip() for line in body):
                errors.append(f"{rel}: '## Alternatives considered' 章节内容不能为空")

    errors.extend(_check_relative_links(note_path, root))
    return errors


def validate_repository(root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    notes_root = root / ".agents" / "notes"
    if not notes_root.is_dir():
        return [f"缺少留档目录: {notes_root.relative_to(root).as_posix()}"]

    for entry in sorted(notes_root.iterdir()):
        rel = entry.relative_to(root).as_posix()
        if entry.is_file():
            if entry.name != "README.md":
                errors.append(f"{rel}: .agents/notes/ 根目录仅允许 README.md")
            else:
                errors.extend(_check_relative_links(entry, root))
            continue
        if entry.name not in LIFECYCLES:
            errors.append(f"{rel}: 非法生命周期目录，仅允许 {sorted(LIFECYCLES)}")
            continue

        lifecycle = entry.name
        for sub in sorted(entry.iterdir()):
            sub_rel = sub.relative_to(root).as_posix()
            if sub.is_file():
                if sub.name != "AGENTS.md":
                    errors.append(f"{sub_rel}: {lifecycle}/ 根目录仅允许 AGENTS.md")
                else:
                    errors.extend(_check_relative_links(sub, root))
                continue
            if sub.name not in CLASSES:
                errors.append(f"{sub_rel}: 非法分类目录，仅允许 {sorted(CLASSES)}")
                continue
            for note in sorted(sub.iterdir()):
                if note.is_dir():
                    errors.append(f"{note.relative_to(root).as_posix()}: 分类目录下禁止继续嵌套子目录")
                    continue
                if note.suffix != ".md":
                    errors.append(f"{note.relative_to(root).as_posix()}: 仅允许 .md 留档文件")
                    continue
                errors.extend(_validate_note_file(note, lifecycle, root))

    standing_docs = [
        root / "AGENTS.md",
        root / "docs" / "AGENTS.md",
        root / "docs" / "fork-changelog.md",
        root / "docs" / "postmortem" / "README.md",
    ]
    postmortem_dir = root / "docs" / "postmortem"
    if postmortem_dir.is_dir():
        for doc in sorted(postmortem_dir.glob("*.md")):
            if doc not in standing_docs:
                standing_docs.append(doc)

    for doc in standing_docs:
        if doc.is_file():
            errors.extend(_check_relative_links(doc, root))

    return errors


def run_check(root: Path = ROOT) -> int:
    errors = validate_repository(root)
    if errors:
        sys.stderr.write("Agent Notes / 文档留档校验失败:\n")
        for err in errors:
            sys.stderr.write(f"  - {err}\n")
        return 1
    sys.stdout.write("verify_agent_notes passed.\n")
    return 0


def main() -> int:
    return run_check()


if __name__ == "__main__":
    raise SystemExit(main())
