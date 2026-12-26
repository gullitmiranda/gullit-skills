#!/usr/bin/env python3
"""Validate SKILL.md frontmatter and relative references.

Stdlib-only, Python 3.10+.
Usage:
    python3 scripts/validate_skills.py [path ...] [--strict] [--root PATH]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ALLOWED_KEYS = frozenset(
    {
        "name",
        "description",
        "license",
        "allowed-tools",
        "metadata",
        "compatibility",
        "disable-model-invocation",
    }
)
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
PATH_RE = re.compile(
    r"(?<![A-Za-z0-9._-])(?:[A-Za-z0-9._-]+/)*(?:references|scripts|assets|templates)/[A-Za-z0-9._/-]+"
)
TOC_HEADING_RE = re.compile(r"^#{1,3}\s+(?:table of contents|contents|toc)\b", re.I)
ANCHOR_LINK_RE = re.compile(r"\[[^\]]+\]\(#[^)]+\)")


class FrontmatterError(ValueError):
    def __init__(self, message: str, line: int | None = None) -> None:
        super().__init__(message)
        self.line = line


@dataclass(frozen=True)
class Issue:
    path: Path
    line: int | None
    severity: str
    message: str

    def format(self) -> str:
        location = str(self.path)
        if self.line is not None:
            location += f":{self.line}"
        return f"{self.severity.upper()} {location}: {self.message}"


@dataclass(frozen=True)
class _NestedBlock:
    lines: tuple[str, ...]


@dataclass
class ParsedFrontmatter:
    values: dict[str, object]
    key_lines: dict[str, int]
    body: str
    body_start_line: int


def _split_frontmatter(text: str, path: Path) -> tuple[list[str], list[str]]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise FrontmatterError("missing opening frontmatter delimiter '---'", 1)
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        raise FrontmatterError("missing closing frontmatter delimiter '---'", 1)
    return lines[1:end], lines[end + 1 :]


def _parse_scalar(raw: str, line: int) -> object:
    value = raw.strip()
    if not value:
        return None
    if value[0] == '"':
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError as exc:
            raise FrontmatterError(f"invalid double-quoted scalar: {exc.msg}", line) from exc
        if not isinstance(parsed, str):
            raise FrontmatterError("double-quoted scalar must be a string", line)
        return parsed
    if value[0] == "'":
        if len(value) < 2 or value[-1] != "'":
            raise FrontmatterError("unterminated single-quoted scalar", line)
        return value[1:-1].replace("''", "'")
    comment = re.search(r"\s+#", value)
    if comment:
        value = value[: comment.start()].rstrip()
    lowered = value.lower()
    if lowered == "true":
        return True
    if lowered == "false":
        return False
    if lowered in {"null", "~"}:
        return None
    return value


def _fold_block(lines: list[str]) -> str:
    paragraphs: list[str] = []
    current: list[str] = []
    for line in lines:
        if line == "":
            if current:
                paragraphs.append(" ".join(current))
                current = []
            paragraphs.append("")
        else:
            current.append(line.strip())
    if current:
        paragraphs.append(" ".join(current))
    return "\n".join(paragraphs).strip("\n")


def _normalize_block(lines: list[str], style: str, chomp: str) -> str:
    if any(line.startswith("\t") for line in lines if line.strip()):
        raise FrontmatterError("tabs are not allowed for YAML block indentation")
    indents = [len(line) - len(line.lstrip(" ")) for line in lines if line.strip()]
    indent = min(indents) if indents else 0
    stripped = [line[indent:] if line.strip() else "" for line in lines]
    value = _fold_block(stripped) if style == ">" else "\n".join(stripped)
    if chomp != "+":
        value = value.rstrip("\n")
    return value


def parse_frontmatter(text: str, path: Path) -> ParsedFrontmatter:
    try:
        fm_lines, body_lines = _split_frontmatter(text, path)
    except FrontmatterError:
        raise
    values: dict[str, object] = {}
    key_lines: dict[str, int] = {}
    index = 0
    while index < len(fm_lines):
        raw = fm_lines[index]
        line_no = index + 2
        if not raw.strip() or raw.lstrip().startswith("#"):
            index += 1
            continue
        if raw.startswith("\t"):
            raise FrontmatterError("tabs are not allowed for YAML indentation", line_no)
        if raw.startswith(" "):
            raise FrontmatterError("unexpected indented line in frontmatter", line_no)
        match = re.match(r"^([A-Za-z0-9_-]+):(.*)$", raw)
        if not match:
            raise FrontmatterError("invalid frontmatter line (expected 'key: value')", line_no)
        key, remainder = match.group(1), match.group(2)
        if key in values:
            raise FrontmatterError(f"duplicate frontmatter key '{key}'", line_no)
        key_lines[key] = line_no
        stripped = remainder.strip()
        if re.fullmatch(r"[>|][+-]?", stripped):
            style, chomp = stripped[0], stripped[1:]
            index += 1
            block_lines: list[str] = []
            while index < len(fm_lines):
                line = fm_lines[index]
                if not line.strip():
                    block_lines.append("")
                    index += 1
                    continue
                if line.startswith((" ", "\t")):
                    block_lines.append(line)
                    index += 1
                    continue
                break
            try:
                values[key] = _normalize_block(block_lines, style, chomp)
            except FrontmatterError as exc:
                raise FrontmatterError(f"invalid block scalar for '{key}': {exc}", line_no) from exc
            continue
        index += 1
        if not stripped:
            nested: list[str] = []
            while index < len(fm_lines):
                line = fm_lines[index]
                if not line.strip():
                    nested.append(line)
                    index += 1
                    continue
                if line.startswith((" ", "\t")):
                    nested.append(line)
                    index += 1
                    continue
                break
            if any(line.strip() for line in nested):
                values[key] = _NestedBlock(tuple(nested))
            else:
                values[key] = None
            continue
        continuation: list[str] = []
        while index < len(fm_lines) and fm_lines[index].startswith(" "):
            continuation.append(fm_lines[index].strip())
            index += 1
        if continuation:
            stripped = stripped + " " + " ".join(continuation)
        values[key] = _parse_scalar(stripped, line_no)
    body_start = len(fm_lines) + 3
    body = "\n".join(body_lines)
    return ParsedFrontmatter(values=values, key_lines=key_lines, body=body, body_start_line=body_start)


def _strip_local_target(raw: str) -> str | None:
    target = raw.strip()
    if " " in target and not target.startswith(("<", ".")):
        target = target.split(" ", 1)[0]
    if target.startswith("<") and target.endswith(">"):
        target = target[1:-1].strip()
    if not target or target.startswith(("#", "http://", "https://", "mailto:", "data:")):
        return None
    if "<" in target or ">" in target or "{" in target or "}" in target:
        return None
    if target.startswith("~") or target.startswith("/"):
        return target
    if "/" not in target and "." not in Path(target).name:
        return None
    return target


def _check_target(
    raw_target: str,
    skill_dir: Path,
    allowed_root: Path,
    issues: list[Issue],
    line_no: int | None,
    source_label: str,
) -> None:
    target = raw_target.split("#", 1)[0]
    if not target:
        return
    candidate = Path(target)
    if candidate.is_absolute() or target.startswith("~"):
        issues.append(
            Issue(skill_dir / "SKILL.md", line_no, "error", f"absolute/local path not allowed ({source_label}: {raw_target})")
        )
        return
    resolved = (skill_dir / candidate).resolve()
    try:
        resolved.relative_to(allowed_root.resolve())
    except ValueError:
        issues.append(
            Issue(
                skill_dir / "SKILL.md",
                line_no,
                "error",
                f"relative reference escapes repository tree ({source_label}: {raw_target})",
            )
        )
        return
    if not resolved.exists():
        issues.append(
            Issue(
                skill_dir / "SKILL.md",
                line_no,
                "error",
                f"referenced path does not exist ({source_label}: {raw_target})",
            )
        )


def _has_toc(text: str) -> bool:
    lines = text.splitlines()
    head = lines[:40]
    if any(TOC_HEADING_RE.match(line.strip()) for line in head):
        return True
    return sum(1 for line in head if ANCHOR_LINK_RE.search(line)) >= 3


def _check_references(
    skill_dir: Path,
    body: str,
    body_start_line: int,
    allowed_root: Path,
    issues: list[Issue],
) -> None:
    for offset, line in enumerate(body.splitlines()):
        line_no = body_start_line + offset
        for match in LINK_RE.finditer(line):
            target = _strip_local_target(match.group(1))
            if target is not None:
                _check_target(target, skill_dir, allowed_root, issues, line_no, "markdown link")
        for match in PATH_RE.finditer(line):
            if line[max(0, match.start() - 2) : match.start()] == "~/":
                continue
            token = match.group(0).rstrip(".,;:)!?")
            if any(ch in token for ch in "<>{}*$| "):
                continue
            if token.endswith("/"):
                continue
            if token.startswith("./"):
                token = token[2:]
            _check_target(token, skill_dir, allowed_root, issues, line_no, "path reference")


def find_repo_root(skill_dir: Path, fallback: Path | None = None) -> Path:
    for parent in [skill_dir, *skill_dir.parents]:
        if (parent / ".git").exists() or ((parent / "skills").is_dir() and (parent / "docs").is_dir()):
            return parent
    if fallback is not None:
        return fallback
    return skill_dir.parent


def validate_skill(skill_dir: Path, repo_root: Path | None = None) -> list[Issue]:
    skill_dir = skill_dir.resolve()
    if skill_dir.is_file():
        if skill_dir.name != "SKILL.md":
            raise ValueError(f"expected SKILL.md path, got {skill_dir}")
        skill_dir = skill_dir.parent
    skill_md = skill_dir / "SKILL.md"
    issues: list[Issue] = []
    if not skill_md.is_file():
        issues.append(Issue(skill_md, None, "error", "SKILL.md not found"))
        return issues
    allowed_root = (repo_root or find_repo_root(skill_dir)).resolve()
    text = skill_md.read_text(encoding="utf-8")
    try:
        parsed = parse_frontmatter(text, skill_md)
    except FrontmatterError as exc:
        issues.append(Issue(skill_md, exc.line, "error", str(exc)))
        return issues
    values = parsed.values
    key_lines = parsed.key_lines
    for key in sorted(set(values) - ALLOWED_KEYS):
        issues.append(
            Issue(
                skill_md,
                key_lines.get(key),
                "error",
                f"unexpected frontmatter key '{key}'; allowed: {', '.join(sorted(ALLOWED_KEYS))}",
            )
        )
    for required in ("name", "description"):
        if required not in values:
            issues.append(Issue(skill_md, 1, "error", f"missing required frontmatter key '{required}'"))
    name = values.get("name")
    if "name" in values:
        if not isinstance(name, str) or not name.strip():
            issues.append(Issue(skill_md, key_lines.get("name"), "error", "name must be a non-empty string"))
        else:
            name = name.strip()
            if not NAME_RE.match(name):
                issues.append(
                    Issue(
                        skill_md,
                        key_lines.get("name"),
                        "error",
                        f"name '{name}' must be kebab-case (lowercase letters, digits, single hyphens)",
                    )
                )
            if len(name) > 64:
                issues.append(Issue(skill_md, key_lines.get("name"), "error", f"name is too long ({len(name)} > 64)"))
            if name != skill_dir.name:
                issues.append(
                    Issue(
                        skill_md,
                        key_lines.get("name"),
                        "error",
                        f"name '{name}' must match directory '{skill_dir.name}'",
                    )
                )
    description = values.get("description")
    if "description" in values:
        if not isinstance(description, str) or not description.strip():
            issues.append(
                Issue(skill_md, key_lines.get("description"), "error", "description must be a non-empty string")
            )
        else:
            stripped_description = description.strip()
            if len(stripped_description) > 1024:
                issues.append(
                    Issue(
                        skill_md,
                        key_lines.get("description"),
                        "error",
                        f"description is too long ({len(stripped_description)} > 1024)",
                    )
                )
            if "<" in stripped_description or ">" in stripped_description:
                issues.append(
                    Issue(skill_md, key_lines.get("description"), "error", "description cannot contain '<' or '>'")
                )
    if "compatibility" in values:
        compatibility = values["compatibility"]
        if not isinstance(compatibility, str):
            issues.append(Issue(skill_md, key_lines.get("compatibility"), "error", "compatibility must be a string"))
        elif len(compatibility.strip()) > 500:
            issues.append(
                Issue(
                    skill_md,
                    key_lines.get("compatibility"),
                    "error",
                    f"compatibility is too long ({len(compatibility.strip())} > 500)",
                )
            )
    if "disable-model-invocation" in values and not isinstance(values["disable-model-invocation"], bool):
        issues.append(
            Issue(
                skill_md,
                key_lines.get("disable-model-invocation"),
                "error",
                "disable-model-invocation must be a boolean",
            )
        )
    _check_references(skill_dir, parsed.body, parsed.body_start_line, allowed_root, issues)
    body_line_count = len(parsed.body.splitlines())
    if body_line_count > 500:
        issues.append(
            Issue(skill_md, None, "warning", f"body has {body_line_count} lines (limit >500 warning)")
        )
    references_dir = skill_dir / "references"
    if references_dir.is_dir():
        for ref in sorted(references_dir.rglob("*.md")):
            ref_text = ref.read_text(encoding="utf-8")
            ref_lines = len(ref_text.splitlines())
            if ref_lines > 300 and not _has_toc(ref_text):
                issues.append(
                    Issue(ref, None, "warning", f"reference has {ref_lines} lines and no table of contents")
                )
    return issues


def discover_skills(paths: list[str], root: Path) -> tuple[list[Path], list[Issue]]:
    issues: list[Issue] = []
    found: list[Path] = []
    if not paths:
        skills_root = root / "skills"
        if not skills_root.is_dir():
            return [], [Issue(skills_root, None, "error", "skills directory not found")]
        return sorted(p.parent for p in skills_root.rglob("SKILL.md")), []
    for raw in paths:
        path = Path(raw).resolve()
        if path.is_file():
            if path.name != "SKILL.md":
                issues.append(Issue(path, None, "error", "expected a SKILL.md file or skill directory"))
            else:
                found.append(path.parent)
        elif path.is_dir():
            if (path / "SKILL.md").is_file():
                found.append(path)
            else:
                nested = sorted(p.parent for p in path.rglob("SKILL.md"))
                if nested:
                    found.extend(nested)
                else:
                    issues.append(Issue(path, None, "error", "no SKILL.md found"))
        else:
            issues.append(Issue(path, None, "error", "path not found"))
    unique = sorted(dict.fromkeys(found))
    return unique, issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate SKILL.md frontmatter and relative references.")
    parser.add_argument("paths", nargs="*", help="Skill directories, SKILL.md files, or roots to scan")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failures")
    parser.add_argument("--root", default=None, help="Repository root allowed for relative references")
    args = parser.parse_args(argv)
    default_root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[1]
    skills, issues = discover_skills(args.paths, default_root)
    for skill_dir in skills:
        repo_root = Path(args.root).resolve() if args.root else find_repo_root(skill_dir, default_root)
        issues.extend(validate_skill(skill_dir, repo_root=repo_root))
    for issue in issues:
        print(issue.format())
    errors = sum(1 for issue in issues if issue.severity == "error")
    warnings = sum(1 for issue in issues if issue.severity == "warning")
    print(f"Checked {len(skills)} skill(s): {errors} error(s), {warnings} warning(s)")
    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
