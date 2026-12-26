#!/usr/bin/env python3
"""Evaluate skill-description triggering with pluggable runtime adapters.

Derived from trigger-eval concepts and Claude stream detection in Anthropic's
skill-creator (anthropics/skills, skills/skill-creator, Apache-2.0); see NOTICE.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import select
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


def parse_skill_md(skill_path: Path) -> tuple[str, str]:
    skill_path = skill_path.resolve()
    if skill_path.is_file() and skill_path.name == "SKILL.md":
        skill_file = skill_path
    else:
        skill_file = skill_path / "SKILL.md"
    try:
        lines = skill_file.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError as exc:
        raise ValueError(f"SKILL.md not found: {skill_file}") from exc
    if not lines or lines[0].strip() != "---":
        raise ValueError(f"SKILL.md missing frontmatter: {skill_file}")
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        raise ValueError(f"SKILL.md missing closing frontmatter delimiter: {skill_file}")
    frontmatter = lines[1:end]
    values: dict[str, str] = {}
    index = 0
    while index < len(frontmatter):
        raw = frontmatter[index]
        if not raw.strip() or raw.lstrip().startswith("#") or raw.startswith((" ", "\t")):
            index += 1
            continue
        match = re.match(r"^([A-Za-z0-9_-]+):(.*)$", raw)
        if not match:
            index += 1
            continue
        key, remainder = match.group(1), match.group(2).strip()
        index += 1
        if remainder in (">", ">-", "|", "|-", ">+", "|+"):
            style = remainder[0]
            block: list[str] = []
            while index < len(frontmatter):
                line = frontmatter[index]
                if not line.strip() or line.startswith((" ", "\t")):
                    block.append(line)
                    index += 1
                    continue
                break
            indents = [len(line) - len(line.lstrip(" ")) for line in block if line.strip()]
            indent = min(indents) if indents else 0
            stripped = [line[indent:] if line.strip() else "" for line in block]
            if style == ">":
                paragraphs: list[str] = []
                current: list[str] = []
                for line in stripped:
                    if line == "":
                        if current:
                            paragraphs.append(" ".join(current))
                            current = []
                        paragraphs.append("")
                    else:
                        current.append(line.strip())
                if current:
                    paragraphs.append(" ".join(current))
                value = "\n".join(paragraphs).strip("\n")
            else:
                value = "\n".join(stripped).rstrip("\n")
            values[key] = value
            continue
        if not remainder:
            continue
        if remainder.startswith('"'):
            try:
                parsed = json.loads(remainder)
            except json.JSONDecodeError:
                parsed = remainder.strip('"')
            values[key] = str(parsed)
        elif remainder.startswith("'"):
            values[key] = remainder[1:-1].replace("''", "'") if remainder.endswith("'") else remainder
        else:
            values[key] = remainder
    name = values.get("name", "").strip()
    description = values.get("description", "").strip()
    if not name or not description:
        raise ValueError(f"SKILL.md requires non-empty name and description: {skill_file}")
    return name, description


def load_queries(path: Path) -> tuple[str | None, list[dict[str, Any]]]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"queries file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {path}: {exc}") from exc
    skill_name: str | None = None
    if isinstance(data, dict):
        raw_queries = data.get("queries")
        raw_name = data.get("skill_name")
        if raw_name is not None:
            if not isinstance(raw_name, str) or not raw_name.strip():
                raise ValueError("skill_name must be a non-empty string")
            skill_name = raw_name.strip()
    elif isinstance(data, list):
        raw_queries = data
    else:
        raise ValueError("trigger queries must be a JSON array or an object with 'queries'")
    if not isinstance(raw_queries, list) or not raw_queries:
        raise ValueError("trigger queries must contain a non-empty 'queries' array")
    queries: list[dict[str, Any]] = []
    seen_ids: set[int] = set()
    for index, item in enumerate(raw_queries):
        if not isinstance(item, dict):
            raise ValueError(f"queries[{index}] must be an object")
        query = item.get("query")
        if not isinstance(query, str) or not query.strip():
            raise ValueError(f"queries[{index}].query must be a non-empty string")
        should_trigger = item.get("should_trigger")
        if not isinstance(should_trigger, bool):
            raise ValueError(f"queries[{index}].should_trigger must be a boolean")
        query_id = item.get("id", index + 1)
        if not isinstance(query_id, int) or isinstance(query_id, bool):
            raise ValueError(f"queries[{index}].id must be an integer")
        if query_id in seen_ids:
            raise ValueError(f"duplicate query id: {query_id}")
        seen_ids.add(query_id)
        entry: dict[str, Any] = {
            "id": query_id,
            "query": query.strip(),
            "should_trigger": should_trigger,
        }
        if item.get("category") is not None:
            entry["category"] = str(item["category"])
        queries.append(entry)
    return skill_name, queries


def split_queries(
    queries: list[dict[str, Any]], holdout: float = 0.4, seed: int = 42
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    if not 0 <= holdout < 1:
        raise ValueError("holdout must be between 0 (disabled) and 1")
    if holdout == 0:
        return sorted(queries, key=lambda item: item["id"]), []
    triggers = [item for item in queries if item["should_trigger"]]
    negatives = [item for item in queries if not item["should_trigger"]]
    if len(triggers) < 2 or len(negatives) < 2:
        raise ValueError(
            "need at least 2 should-trigger and 2 should-not-trigger queries for a stratified split"
        )
    rng = random.Random(seed)
    rng.shuffle(triggers)
    rng.shuffle(negatives)
    trigger_test = max(1, int(len(triggers) * holdout))
    negative_test = max(1, int(len(negatives) * holdout))
    test = sorted(
        triggers[:trigger_test] + negatives[:negative_test], key=lambda item: item["id"]
    )
    train = sorted(
        triggers[trigger_test:] + negatives[negative_test:], key=lambda item: item["id"]
    )
    return train, test


def _plan_markdown(plan: dict[str, Any]) -> str:
    lines = [
        f"# Trigger Eval Plan: {plan['skill_name']}",
        "",
        f"Skill path: `{plan['skill_path']}`",
        f"Adapter: `{plan['adapter']}`",
        f"Seed: {plan['seed']} · Holdout: {plan['holdout']} · Runs/query: {plan['runs_per_query']} · Threshold: {plan['trigger_threshold']}",
        "",
        "## Description under test",
        "",
        "```text",
        plan["description"],
        "```",
        "",
        "## Execution instructions",
        "",
        plan["execution_contract"]["prompt"],
        "",
        f"Expected result: {plan['execution_contract']['expected_output']}",
        "",
    ]
    for split_name in ("train", "test"):
        items = plan[split_name]
        lines.extend([f"## {split_name.title()} queries ({len(items)})", ""])
        lines.append("| ID | Should trigger | Category | Query |")
        lines.append("| --- | --- | --- | --- |")
        for item in items:
            query = item["query"].replace("|", "\\|").replace("\n", " ")
            category = item.get("category", "")
            lines.append(
                f"| {item['id']} | {'yes' if item['should_trigger'] else 'no'} | {category} | {query} |"
            )
        lines.append("")
    return "\n".join(lines)


def run_dry_run(request: dict[str, Any]) -> dict[str, Any]:
    train, test = split_queries(request["queries"], holdout=request["holdout"], seed=request["seed"])
    workspace = Path(request["workspace"]).resolve()
    workspace.mkdir(parents=True, exist_ok=True)
    plan = {
        "skill_name": request["skill_name"],
        "skill_path": str(Path(request["skill_path"]).resolve()),
        "description": request["description"],
        "adapter": "dry-run",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "seed": request["seed"],
        "holdout": request["holdout"],
        "runs_per_query": request["runs_per_query"],
        "trigger_threshold": request["trigger_threshold"],
        "train": train,
        "test": test,
        "execution_contract": {
            "prompt": (
                "For each query below, run it in an isolated workspace with the skill "
                "available and record whether the skill was consulted (triggered=true/false). "
                "Repeat each query runs_per_query times. Do not reveal expected should_trigger labels."
            ),
            "expected_output": (
                'JSON lines: {"query_id": <id>, "run": <1..runs_per_query>, "triggered": <true|false>}'
            ),
        },
    }
    plan_json = workspace / "trigger_plan.json"
    plan_md = workspace / "trigger_plan.md"
    plan_json.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    plan_md.write_text(_plan_markdown(plan), encoding="utf-8")
    return {
        "adapter": "dry-run",
        "skill_name": request["skill_name"],
        "train_count": len(train),
        "test_count": len(test),
        "plan_json": str(plan_json),
        "plan_md": str(plan_md),
    }


class TriggerStreamParser:
    """Incrementally parse Claude Code stream-json for a skill trigger event."""

    def __init__(self, marker: str) -> None:
        self.marker = marker
        self.pending_tool: str | None = None
        self.accumulated = ""

    def feed(self, line: str) -> bool | None:
        line = line.strip()
        if not line:
            return None
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            return None
        if not isinstance(event, dict):
            return None
        event_type = event.get("type")
        if event_type == "stream_event":
            stream_event = event.get("event", {})
            if not isinstance(stream_event, dict):
                return None
            stream_type = stream_event.get("type")
            if stream_type == "content_block_start":
                block = stream_event.get("content_block", {})
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    tool_name = block.get("name", "")
                    if tool_name in ("Skill", "Read"):
                        self.pending_tool = tool_name
                        self.accumulated = ""
                    else:
                        return False
            elif stream_type == "content_block_delta" and self.pending_tool:
                delta = stream_event.get("delta", {})
                if isinstance(delta, dict) and delta.get("type") == "input_json_delta":
                    self.accumulated += str(delta.get("partial_json", ""))
                    if self.marker in self.accumulated:
                        return True
            elif stream_type in ("content_block_stop", "message_stop"):
                if self.pending_tool:
                    return self.marker in self.accumulated
                if stream_type == "message_stop":
                    return False
        elif event_type == "assistant":
            message = event.get("message", {})
            if isinstance(message, dict):
                for item in message.get("content", []):
                    if not isinstance(item, dict) or item.get("type") != "tool_use":
                        continue
                    tool_name = item.get("name", "")
                    tool_input = item.get("input", {})
                    if not isinstance(tool_input, dict):
                        tool_input = {}
                    if tool_name == "Skill" and self.marker in str(tool_input.get("skill", "")):
                        return True
                    if tool_name == "Read" and self.marker in str(tool_input.get("file_path", "")):
                        return True
                    return False
        elif event_type == "result":
            return False
        return None


class ClaudeCodeAdapter:
    name = "claude"

    def run_query(
        self,
        skill_name: str,
        description: str,
        query: str,
        timeout: int = 30,
        model: str | None = None,
    ) -> bool:
        if shutil.which("claude") is None:
            raise RuntimeError(
                "Claude CLI not found on PATH. Install Claude Code and authenticate, "
                "or use --adapter dry-run to generate a portable execution plan."
            )
        marker = f"{skill_name}-trigger-{uuid.uuid4().hex[:8]}"
        with tempfile.TemporaryDirectory(prefix="skill-eval-") as temporary:
            project = Path(temporary)
            commands_dir = project / ".claude" / "commands"
            commands_dir.mkdir(parents=True)
            indented_description = "\n  ".join(description.splitlines())
            (commands_dir / f"{marker}.md").write_text(
                "---\n"
                "description: |\n"
                f"  {indented_description}\n"
                "---\n\n"
                f"# {skill_name}\n\n"
                f"This skill handles: {description}\n",
                encoding="utf-8",
            )
            command = [
                "claude",
                "-p",
                query,
                "--output-format",
                "stream-json",
                "--verbose",
                "--include-partial-messages",
            ]
            if model:
                command.extend(["--model", model])
            environment = {key: value for key, value in os.environ.items() if key != "CLAUDECODE"}
            try:
                process = subprocess.Popen(
                    command,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    cwd=str(project),
                    env=environment,
                )
            except FileNotFoundError as exc:
                raise RuntimeError("Claude CLI not found on PATH.") from exc
            parser = TriggerStreamParser(marker)
            started = time.time()
            buffer = ""
            try:
                while True:
                    remaining = timeout - (time.time() - started)
                    if remaining <= 0:
                        return False
                    if process.poll() is not None:
                        rest = process.stdout.read() if process.stdout else b""
                        if rest:
                            buffer += rest.decode("utf-8", errors="replace")
                        break
                    ready, _, _ = select.select([process.stdout], [], [], min(1.0, remaining))
                    if not ready:
                        continue
                    chunk = os.read(process.stdout.fileno(), 8192)
                    if not chunk:
                        break
                    buffer += chunk.decode("utf-8", errors="replace")
                    while "\n" in buffer:
                        line, buffer = buffer.split("\n", 1)
                        verdict = parser.feed(line)
                        if verdict is not None:
                            return verdict
                if buffer.strip():
                    for line in buffer.splitlines():
                        verdict = parser.feed(line)
                        if verdict is not None:
                            return verdict
                return_code = process.poll()
                if return_code is None:
                    try:
                        return_code = process.wait(timeout=1)
                    except subprocess.TimeoutExpired:
                        return_code = 0
                stderr = process.stderr.read().decode("utf-8", errors="replace") if process.stderr else ""
                if return_code not in (0, None):
                    lower = stderr.lower()
                    hint = ""
                    if any(word in lower for word in ("auth", "login", "api key", "credential")):
                        hint = " Check that Claude Code is authenticated."
                    raise RuntimeError(
                        f"claude -p failed with exit code {return_code}: {stderr.strip()}{hint}"
                    )
                return False
            finally:
                if process.poll() is None:
                    process.kill()
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    pass


def run_claude(request: dict[str, Any]) -> dict[str, Any]:
    adapter = ClaudeCodeAdapter()
    results = []
    for query_item in request["queries"]:
        runs = request["runs_per_query"]
        triggers = 0
        for _ in range(runs):
            if adapter.run_query(
                request["skill_name"],
                request["description"],
                query_item["query"],
                timeout=request["timeout"],
                model=request["model"],
            ):
                triggers += 1
        trigger_rate = triggers / runs
        should_trigger = query_item["should_trigger"]
        passed = (
            trigger_rate >= request["trigger_threshold"]
            if should_trigger
            else trigger_rate < request["trigger_threshold"]
        )
        results.append(
            {
                "query_id": query_item["id"],
                "query": query_item["query"],
                "should_trigger": should_trigger,
                "trigger_rate": trigger_rate,
                "triggers": triggers,
                "runs": runs,
                "pass": passed,
            }
        )
    passed_count = sum(1 for result in results if result["pass"])
    summary = {
        "skill_name": request["skill_name"],
        "adapter": "claude",
        "description": request["description"],
        "results": results,
        "summary": {
            "passed": passed_count,
            "total": len(results),
            "pass_rate": round(passed_count / len(results), 4) if results else 0.0,
        },
    }
    workspace = Path(request["workspace"]).resolve()
    workspace.mkdir(parents=True, exist_ok=True)
    results_path = workspace / "trigger_results.json"
    results_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return {
        "adapter": "claude",
        "skill_name": request["skill_name"],
        "passed": passed_count,
        "total": len(results),
        "results_json": str(results_path),
    }


ADAPTERS: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
    "dry-run": run_dry_run,
    "claude": run_claude,
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate skill triggering with a runtime adapter.")
    parser.add_argument("--skill-path", required=True, help="Skill directory containing SKILL.md")
    parser.add_argument("--queries", required=True, help="Path to trigger_queries.json")
    parser.add_argument("--workspace", required=True, help="Directory for plans/results")
    parser.add_argument("--adapter", choices=sorted(ADAPTERS), default="dry-run")
    parser.add_argument("--runs-per-query", type=int, default=3)
    parser.add_argument("--trigger-threshold", type=float, default=0.5)
    parser.add_argument("--holdout", type=float, default=0.4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument("--model", default=None)
    args = parser.parse_args(argv)
    if args.runs_per_query < 1:
        print("error: --runs-per-query must be >= 1", file=sys.stderr)
        return 1
    if not 0 < args.trigger_threshold <= 1:
        print("error: --trigger-threshold must be in (0, 1]", file=sys.stderr)
        return 1
    try:
        skill_name, description = parse_skill_md(Path(args.skill_path))
        query_skill_name, queries = load_queries(Path(args.queries))
        if query_skill_name and query_skill_name != skill_name:
            raise ValueError(
                f"queries file skill_name '{query_skill_name}' does not match skill '{skill_name}'"
            )
        request = {
            "skill_name": skill_name,
            "skill_path": str(Path(args.skill_path).resolve()),
            "description": description,
            "queries": queries,
            "workspace": str(Path(args.workspace).resolve()),
            "runs_per_query": args.runs_per_query,
            "trigger_threshold": args.trigger_threshold,
            "holdout": args.holdout,
            "seed": args.seed,
            "timeout": args.timeout,
            "model": args.model,
        }
        summary = ADAPTERS[args.adapter](request)
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
