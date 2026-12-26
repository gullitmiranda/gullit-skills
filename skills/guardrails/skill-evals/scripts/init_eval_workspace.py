#!/usr/bin/env python3
"""Initialize an eval workspace for a skill.

Derived from concepts and workspace layout in Anthropic's skill-creator
(anthropics/skills, skills/skill-creator, Apache-2.0); see NOTICE.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


def load_evals(evals_path: Path, default_skill_name: str) -> tuple[str, list[dict[str, Any]]]:
    try:
        data = json.loads(evals_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"evals file not found: {evals_path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {evals_path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("evals.json must be a JSON object with an 'evals' array")
    skill_name = data.get("skill_name") or default_skill_name
    if not isinstance(skill_name, str) or not skill_name.strip():
        raise ValueError("skill_name must be a non-empty string when present")
    raw_evals = data.get("evals")
    if not isinstance(raw_evals, list) or not raw_evals:
        raise ValueError("evals.json must contain a non-empty 'evals' array")
    evals: list[dict[str, Any]] = []
    seen_ids: set[int] = set()
    for index, item in enumerate(raw_evals):
        if not isinstance(item, dict):
            raise ValueError(f"evals[{index}] must be an object")
        eval_id = item.get("id")
        if not isinstance(eval_id, int) or isinstance(eval_id, bool):
            raise ValueError(f"evals[{index}].id must be an integer")
        if eval_id in seen_ids:
            raise ValueError(f"duplicate eval id: {eval_id}")
        seen_ids.add(eval_id)
        prompt = item.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError(f"evals[{index}].prompt must be a non-empty string")
        name = item.get("name") or f"eval-{eval_id}"
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"evals[{index}].name must be a non-empty string")
        expected = item.get("expected_output") or ""
        if not isinstance(expected, str):
            raise ValueError(f"evals[{index}].expected_output must be a string")
        files = item.get("files") or []
        if not isinstance(files, list) or any(not isinstance(entry, str) for entry in files):
            raise ValueError(f"evals[{index}].files must be a list of strings")
        assertions = item.get("assertions") or []
        if not isinstance(assertions, list) or any(not isinstance(entry, str) for entry in assertions):
            raise ValueError(f"evals[{index}].assertions must be a list of strings")
        evals.append(
            {
                "id": eval_id,
                "name": name,
                "prompt": prompt,
                "expected_output": expected,
                "files": files,
                "assertions": assertions,
            }
        )
    return skill_name.strip(), evals


def next_iteration_number(workspace: Path) -> int:
    if not workspace.is_dir():
        return 1
    numbers = []
    for child in workspace.iterdir():
        match = re.fullmatch(r"iteration-(\d+)", child.name)
        if child.is_dir() and match:
            numbers.append(int(match.group(1)))
    return max(numbers, default=0) + 1


def init_workspace(
    skill_path: Path,
    evals_path: Path | None,
    workspace: Path,
    iteration: int | None = None,
) -> dict[str, Any]:
    skill_path = skill_path.resolve()
    if not skill_path.is_dir() or not (skill_path / "SKILL.md").is_file():
        raise ValueError(f"skill path must be a directory containing SKILL.md: {skill_path}")
    evals_path = (evals_path or (skill_path / "evals" / "evals.json")).resolve()
    skill_name, evals = load_evals(evals_path, skill_path.name)
    workspace = workspace.resolve()
    number = iteration if iteration is not None else next_iteration_number(workspace)
    if number < 1:
        raise ValueError("iteration must be a positive integer")
    iteration_dir = workspace / f"iteration-{number}"
    if iteration_dir.exists() and any(iteration_dir.iterdir()):
        raise ValueError(f"iteration directory already exists and is not empty: {iteration_dir}")
    iteration_dir.mkdir(parents=True, exist_ok=True)
    created = []
    for eval_item in evals:
        eval_dir = iteration_dir / f"eval-{eval_item['id']}"
        with_skill_dir = eval_dir / "with_skill"
        baseline_dir = eval_dir / "baseline"
        (with_skill_dir / "outputs").mkdir(parents=True, exist_ok=True)
        (baseline_dir / "outputs").mkdir(parents=True, exist_ok=True)
        metadata = {
            "eval_id": eval_item["id"],
            "eval_name": eval_item["name"],
            "prompt": eval_item["prompt"],
            "expected_output": eval_item["expected_output"],
            "files": eval_item["files"],
            "assertions": eval_item["assertions"],
        }
        (eval_dir / "eval_metadata.json").write_text(
            json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
        )
        created.append({"eval_id": eval_item["id"], "eval_name": eval_item["name"], "dir": str(eval_dir)})
    return {
        "skill_name": skill_name,
        "workspace": str(workspace),
        "iteration": number,
        "iteration_dir": str(iteration_dir),
        "evals": created,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Initialize a skill eval workspace.")
    parser.add_argument("--skill-path", required=True, help="Directory containing SKILL.md")
    parser.add_argument("--evals", default=None, help="Path to evals.json (default: <skill>/evals/evals.json)")
    parser.add_argument("--workspace", required=True, help="Workspace directory for iterations")
    parser.add_argument("--iteration", type=int, default=None, help="Iteration number (default: next free)")
    args = parser.parse_args(argv)
    try:
        summary = init_workspace(
            Path(args.skill_path),
            Path(args.evals) if args.evals else None,
            Path(args.workspace),
            args.iteration,
        )
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
