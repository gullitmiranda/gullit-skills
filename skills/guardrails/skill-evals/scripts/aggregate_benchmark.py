#!/usr/bin/env python3
"""Aggregate grading.json and timing.json into benchmark.json and benchmark.md.

Derived from concepts and benchmark structures in Anthropic's skill-creator
(anthropics/skills, skills/skill-creator, Apache-2.0); see NOTICE.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CONFIGS = ("with_skill", "baseline")
METRICS = ("pass_rate", "time_seconds", "tokens")


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _stats(values: list[float]) -> dict[str, float | int]:
    if not values:
        return {"mean": 0.0, "stddev": 0.0, "min": 0.0, "max": 0.0, "count": 0}
    count = len(values)
    mean = sum(values) / count
    if count > 1:
        variance = sum((value - mean) ** 2 for value in values) / (count - 1)
        stddev = math.sqrt(variance)
    else:
        stddev = 0.0
    return {
        "mean": round(mean, 4),
        "stddev": round(stddev, 4),
        "min": round(min(values), 4),
        "max": round(max(values), 4),
        "count": count,
    }


def _run_dirs(config_dir: Path) -> list[Path]:
    if not config_dir.is_dir():
        return []
    if (config_dir / "grading.json").is_file():
        return [config_dir]
    return sorted(
        directory
        for directory in config_dir.glob("run-*")
        if directory.is_dir() and (directory / "grading.json").is_file()
    )


def _load_run(run_dir: Path, warnings: list[str], eval_id: int, config: str) -> dict[str, float]:
    grading = _read_json(run_dir / "grading.json")
    if not isinstance(grading, dict):
        raise ValueError(f"grading.json must be an object: {run_dir / 'grading.json'}")
    expectations = grading.get("expectations")
    if not isinstance(expectations, list):
        raise ValueError(f"grading.json expectations must be a list: {run_dir / 'grading.json'}")
    if not expectations:
        warnings.append(f"eval-{eval_id} {config}: grading.json has no expectations")
    passed = sum(
        1 for expectation in expectations if isinstance(expectation, dict) and expectation.get("passed") is True
    )
    total = len(expectations)
    pass_rate = passed / total if total else 0.0
    timing_path = run_dir / "timing.json"
    timing: dict[str, Any] = {}
    if timing_path.is_file():
        loaded = _read_json(timing_path)
        if isinstance(loaded, dict):
            timing = loaded
    else:
        warnings.append(f"eval-{eval_id} {config}: missing timing.json")
    tokens = timing.get("total_tokens")
    if not isinstance(tokens, (int, float)) or isinstance(tokens, bool):
        if timing_path.is_file():
            warnings.append(f"eval-{eval_id} {config}: missing total_tokens")
        tokens = 0.0
    seconds = timing.get("total_duration_seconds")
    if not isinstance(seconds, (int, float)) or isinstance(seconds, bool):
        milliseconds = timing.get("duration_ms")
        if isinstance(milliseconds, (int, float)) and not isinstance(milliseconds, bool):
            seconds = milliseconds / 1000.0
        else:
            if timing_path.is_file():
                warnings.append(f"eval-{eval_id} {config}: missing duration")
            seconds = 0.0
    return {"pass_rate": float(pass_rate), "time_seconds": float(seconds), "tokens": float(tokens)}


def _derive_skill_name(iteration_dir: Path) -> str:
    workspace = iteration_dir.parent.name
    return workspace.removesuffix("-workspace") or "skill"


def _iteration_number(iteration_dir: Path) -> int:
    match = re.fullmatch(r"iteration-(\d+)", iteration_dir.name)
    return int(match.group(1)) if match else 0


def aggregate(iteration_dir: Path, skill_name: str | None = None) -> dict[str, Any]:
    iteration_dir = iteration_dir.resolve()
    if not iteration_dir.is_dir():
        raise ValueError(f"iteration directory not found: {iteration_dir}")
    eval_dirs = sorted(
        (child for child in iteration_dir.iterdir() if child.is_dir() and re.fullmatch(r"eval-\d+", child.name)),
        key=lambda path: int(path.name.split("-", 1)[1]),
    )
    if not eval_dirs:
        raise ValueError(f"no eval-<id> directories found in {iteration_dir}")
    warnings: list[str] = []
    all_runs: dict[str, list[dict[str, float]]] = {config: [] for config in CONFIGS}
    evals_out: list[dict[str, Any]] = []
    for eval_dir in eval_dirs:
        metadata_path = eval_dir / "eval_metadata.json"
        metadata: dict[str, Any] = {}
        if metadata_path.is_file():
            loaded = _read_json(metadata_path)
            if isinstance(loaded, dict):
                metadata = loaded
        eval_id = int(metadata.get("eval_id", eval_dir.name.split("-", 1)[1]))
        eval_name = metadata.get("eval_name") or f"eval-{eval_id}"
        entry: dict[str, Any] = {"eval_id": eval_id, "eval_name": eval_name}
        for config in CONFIGS:
            run_dirs = _run_dirs(eval_dir / config)
            if not run_dirs:
                warnings.append(f"eval-{eval_id}: missing {config} grading.json")
                entry[config] = {"pass_rate": None, "time_seconds": None, "tokens": None, "runs": 0}
                continue
            runs = [_load_run(run_dir, warnings, eval_id, config) for run_dir in run_dirs]
            all_runs[config].extend(runs)
            entry[config] = {
                "pass_rate": round(sum(run["pass_rate"] for run in runs) / len(runs), 4),
                "time_seconds": round(sum(run["time_seconds"] for run in runs) / len(runs), 4),
                "tokens": round(sum(run["tokens"] for run in runs) / len(runs), 4),
                "runs": len(runs),
            }
        has_both = entry["with_skill"]["runs"] > 0 and entry["baseline"]["runs"] > 0
        entry["delta"] = (
            {
                metric: round(entry["with_skill"][metric] - entry["baseline"][metric], 4)
                for metric in METRICS
            }
            if has_both
            else {metric: None for metric in METRICS}
        )
        evals_out.append(entry)
    configurations = {
        config: {metric: _stats([run[metric] for run in all_runs[config]]) for metric in METRICS}
        for config in CONFIGS
    }
    has_both_overall = bool(all_runs["with_skill"]) and bool(all_runs["baseline"])
    delta = {
        metric: (
            round(
                configurations["with_skill"][metric]["mean"]
                - configurations["baseline"][metric]["mean"],
                4,
            )
            if has_both_overall
            else None
        )
        for metric in METRICS
    }
    return {
        "skill_name": skill_name or _derive_skill_name(iteration_dir),
        "iteration": _iteration_number(iteration_dir),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "configurations": configurations,
        "delta": delta,
        "evals": evals_out,
        "warnings": warnings,
    }


def _format_stats(stats: dict[str, Any]) -> str:
    if not stats.get("count"):
        return "n/a"
    return (
        f"{stats['mean']:.4f} ± {stats['stddev']:.4f} "
        f"(min {stats['min']:.4f}, max {stats['max']:.4f}, n={stats['count']})"
    )


def _format_delta(value: float | None) -> str:
    return "n/a" if value is None else f"{value:+.4f}"


def _format_number(value: float | None, digits: int) -> str:
    return "n/a" if value is None else f"{value:.{digits}f}"


def render_markdown(benchmark: dict[str, Any]) -> str:
    lines = [
        f"# Benchmark: {benchmark['skill_name']} (iteration {benchmark['iteration']})",
        "",
        f"Generated: {benchmark['generated_at']}",
        "",
        "| Metric | with_skill | baseline | delta |",
        "| --- | --- | --- | --- |",
    ]
    for metric in METRICS:
        lines.append(
            f"| {metric} | {_format_stats(benchmark['configurations']['with_skill'][metric])} | "
            f"{_format_stats(benchmark['configurations']['baseline'][metric])} | "
            f"{_format_delta(benchmark['delta'][metric])} |"
        )
    lines.extend(
        [
            "",
            "| Eval | with_skill pass | baseline pass | delta | with_skill tokens | baseline tokens |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )
    for entry in benchmark["evals"]:
        with_rate = entry["with_skill"]["pass_rate"]
        base_rate = entry["baseline"]["pass_rate"]
        with_tokens = entry["with_skill"]["tokens"]
        base_tokens = entry["baseline"]["tokens"]
        lines.append(
            f"| {entry['eval_id']}: {entry['eval_name']} | "
            f"{_format_number(with_rate, 4)} | "
            f"{_format_number(base_rate, 4)} | "
            f"{_format_delta(entry['delta']['pass_rate'])} | "
            f"{_format_number(with_tokens, 0)} | "
            f"{_format_number(base_tokens, 0)} |"
        )
    if benchmark["warnings"]:
        lines.extend(["", "## Warnings", ""])
        lines.extend(f"- {warning}" for warning in benchmark["warnings"])
    return "\n".join(lines) + "\n"


def write_benchmark(iteration_dir: Path, skill_name: str | None = None, output_dir: Path | None = None) -> Path:
    benchmark = aggregate(iteration_dir, skill_name=skill_name)
    output_dir = (output_dir or iteration_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "benchmark.json").write_text(json.dumps(benchmark, indent=2) + "\n", encoding="utf-8")
    markdown = render_markdown(benchmark)
    (output_dir / "benchmark.md").write_text(markdown, encoding="utf-8")
    return output_dir / "benchmark.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Aggregate eval runs into benchmark.json and benchmark.md.")
    parser.add_argument("iteration_dir", help="iteration-<N> directory")
    parser.add_argument("--skill-name", default=None, help="Skill name for the benchmark")
    parser.add_argument("--output-dir", default=None, help="Directory for benchmark files (default: iteration dir)")
    args = parser.parse_args(argv)
    try:
        output = write_benchmark(
            Path(args.iteration_dir),
            skill_name=args.skill_name,
            output_dir=Path(args.output_dir) if args.output_dir else None,
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
