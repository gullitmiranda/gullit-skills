#!/usr/bin/env python3
"""Generate a static offline HTML review packet for an eval iteration.

Derived from review-viewer concepts in Anthropic's skill-creator
(anthropics/skills, skills/skill-creator, Apache-2.0); see NOTICE.
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

TEXT_EXTENSIONS = {
    ".csv",
    ".htm",
    ".html",
    ".ini",
    ".js",
    ".json",
    ".log",
    ".md",
    ".py",
    ".sh",
    ".toml",
    ".ts",
    ".txt",
    ".xml",
    ".yaml",
    ".yml",
}
IMAGE_MIME = {
    ".gif": "image/gif",
    ".jpeg": "image/jpeg",
    ".jpg": "image/jpeg",
    ".png": "image/png",
    ".svg": "image/svg+xml",
    ".webp": "image/webp",
}
MAX_TEXT_BYTES = 64 * 1024
MAX_PREVIEW_CHARS = 8000
MAX_IMAGE_BYTES = 512 * 1024


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _fmt_number(value: Any, spec: str) -> str:
    if value is None:
        return "n/a"
    return format(value, spec)


def _load_outputs(outputs_dir: Path) -> list[dict[str, Any]]:
    if not outputs_dir.is_dir():
        return []
    files: list[dict[str, Any]] = []
    for path in sorted(outputs_dir.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(outputs_dir).as_posix()
        size = path.stat().st_size
        extension = path.suffix.lower()
        if extension in IMAGE_MIME and size <= MAX_IMAGE_BYTES:
            encoded = base64.b64encode(path.read_bytes()).decode("ascii")
            files.append(
                {
                    "path": relative,
                    "size": size,
                    "kind": "image",
                    "mime": IMAGE_MIME[extension],
                    "data_uri": f"data:{IMAGE_MIME[extension]};base64,{encoded}",
                }
            )
        elif extension in TEXT_EXTENSIONS or size <= MAX_TEXT_BYTES:
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                files.append({"path": relative, "size": size, "kind": "binary"})
                continue
            truncated = len(text) > MAX_PREVIEW_CHARS
            files.append(
                {
                    "path": relative,
                    "size": size,
                    "kind": "text",
                    "content": text[:MAX_PREVIEW_CHARS],
                    "truncated": truncated,
                }
            )
        else:
            files.append({"path": relative, "size": size, "kind": "binary"})
    return files


def _outputs_for(config_dir: Path) -> dict[str, Any]:
    return {
        "outputs": _load_outputs(config_dir / "outputs"),
        "grading": _read_json(config_dir / "grading.json") if (config_dir / "grading.json").is_file() else None,
        "timing": _read_json(config_dir / "timing.json") if (config_dir / "timing.json").is_file() else None,
    }


def _load_iteration(iteration_dir: Path) -> dict[str, Any]:
    evals: list[dict[str, Any]] = []
    feedback_path = iteration_dir / "feedback.json"
    feedback: list[dict[str, Any]] = []
    if feedback_path.is_file():
        loaded = _read_json(feedback_path)
        if isinstance(loaded, dict) and isinstance(loaded.get("reviews"), list):
            feedback = loaded["reviews"]
    for eval_dir in sorted(
        (child for child in iteration_dir.iterdir() if child.is_dir() and re.fullmatch(r"eval-\d+", child.name)),
        key=lambda path: int(path.name.split("-", 1)[1]),
    ):
        metadata_path = eval_dir / "eval_metadata.json"
        metadata: dict[str, Any] = {}
        if metadata_path.is_file():
            loaded = _read_json(metadata_path)
            if isinstance(loaded, dict):
                metadata = loaded
        eval_id = int(metadata.get("eval_id", eval_dir.name.split("-", 1)[1]))
        evals.append(
            {
                "eval_id": eval_id,
                "eval_name": metadata.get("eval_name") or f"eval-{eval_id}",
                "prompt": metadata.get("prompt", ""),
                "expected_output": metadata.get("expected_output", ""),
                "assertions": metadata.get("assertions", []),
                "with_skill": _outputs_for(eval_dir / "with_skill"),
                "baseline": _outputs_for(eval_dir / "baseline"),
            }
        )
    return {"name": iteration_dir.name, "evals": evals, "feedback": feedback}


def _resolve_previous(path: Path, current: Path) -> Path | None:
    if not path.is_dir():
        return None
    if any(child.is_dir() and re.fullmatch(r"eval-\d+", child.name) for child in path.iterdir()):
        return path.resolve()
    iterations = sorted(
        (
            child
            for child in path.iterdir()
            if child.is_dir() and re.fullmatch(r"iteration-\d+", child.name)
        ),
        key=lambda item: int(item.name.split("-", 1)[1]),
    )
    candidates = [item for item in iterations if item.resolve() != current.resolve()]
    return candidates[-1].resolve() if candidates else None


def _render_outputs(files: list[dict[str, Any]]) -> str:
    if not files:
        return '<p class="muted">No output files.</p>'
    parts: list[str] = []
    for item in files:
        label = f"{item['path']} ({item['size']} bytes)"
        if item["kind"] == "text":
            note = " [truncated]" if item.get("truncated") else ""
            parts.append(
                f"<details open><summary>{_esc(label)}{_esc(note)}</summary>"
                f"<pre>{_esc(item['content'])}</pre></details>"
            )
        elif item["kind"] == "image":
            parts.append(
                f"<details open><summary>{_esc(label)}</summary>"
                f'<img alt="{_esc(item["path"])}" src="{_esc(item["data_uri"])}"></details>'
            )
        else:
            parts.append(f"<p class=\"muted\">{_esc(label)} — binary output not embedded</p>")
    return "\n".join(parts)


def _render_grading(grading: dict[str, Any] | None, timing: dict[str, Any] | None) -> str:
    parts: list[str] = []
    if timing:
        tokens = timing.get("total_tokens", "n/a")
        seconds = timing.get("total_duration_seconds")
        if seconds is None and timing.get("duration_ms") is not None:
            seconds = round(float(timing["duration_ms"]) / 1000.0, 3)
        parts.append(f"<p class=\"meta\">Tokens: {_esc(tokens)} · Seconds: {_esc(seconds if seconds is not None else 'n/a')}</p>")
    if not grading:
        parts.append('<p class="muted">No grading.json.</p>')
        return "\n".join(parts)
    expectations = grading.get("expectations") or []
    if not isinstance(expectations, list) or not expectations:
        parts.append('<p class="muted">No expectations recorded.</p>')
    else:
        items = []
        for expectation in expectations:
            passed = bool(isinstance(expectation, dict) and expectation.get("passed") is True)
            status = "PASS" if passed else "FAIL"
            css = "pass" if passed else "fail"
            text = expectation.get("text", "") if isinstance(expectation, dict) else ""
            evidence = expectation.get("evidence", "") if isinstance(expectation, dict) else ""
            items.append(
                f'<li class="{css}"><strong>{status}</strong> {_esc(text)}'
                f'<div class="evidence">{_esc(evidence)}</div></li>'
            )
        parts.append('<ul class="expectations">' + "".join(items) + "</ul>")
    if isinstance(grading, dict) and grading.get("notes"):
        parts.append(f"<p class=\"meta\">Notes: {_esc(grading['notes'])}</p>")
    return "\n".join(parts)


def _render_benchmark(benchmark: dict[str, Any] | None) -> str:
    if not benchmark:
        return '<p class="muted">No benchmark.json found for this iteration.</p>'
    parts = ['<table><thead><tr><th>Metric</th><th>with_skill</th><th>baseline</th><th>delta</th></tr></thead><tbody>']
    configurations = benchmark.get("configurations", {})
    delta = benchmark.get("delta", {})
    for metric in ("pass_rate", "time_seconds", "tokens"):
        cells = []
        for config in ("with_skill", "baseline"):
            stats = configurations.get(config, {}).get(metric, {})
            if stats.get("count"):
                cells.append(
                    f"{stats.get('mean', 0):.4f} ± {stats.get('stddev', 0):.4f} "
                    f"(min {stats.get('min', 0):.4f}, max {stats.get('max', 0):.4f}, n={stats.get('count')})"
                )
            else:
                cells.append("n/a")
        delta_value = delta.get(metric)
        delta_text = "n/a" if delta_value is None else f"{delta_value:+.4f}"
        parts.append(f"<tr><td>{_esc(metric)}</td><td>{_esc(cells[0])}</td><td>{_esc(cells[1])}</td><td>{_esc(delta_text)}</td></tr>")
    parts.append("</tbody></table>")
    evals = benchmark.get("evals", [])
    if evals:
        parts.append(
            "<h3>Per eval</h3><table><thead><tr><th>Eval</th><th>with_skill pass</th>"
            "<th>baseline pass</th><th>delta</th><th>with_skill tokens</th><th>baseline tokens</th></tr></thead><tbody>"
        )
        for entry in evals:
            with_rate = entry.get("with_skill", {}).get("pass_rate")
            base_rate = entry.get("baseline", {}).get("pass_rate")
            rate_delta = (entry.get("delta") or {}).get("pass_rate")
            with_tokens = entry.get("with_skill", {}).get("tokens")
            base_tokens = entry.get("baseline", {}).get("tokens")
            parts.append(
                "<tr>"
                f"<td>{_esc(entry.get('eval_id'))}: {_esc(entry.get('eval_name'))}</td>"
                f"<td>{_fmt_number(with_rate, '.4f')}</td>"
                f"<td>{_fmt_number(base_rate, '.4f')}</td>"
                f"<td>{_fmt_number(rate_delta, '+.4f')}</td>"
                f"<td>{_fmt_number(with_tokens, '.0f')}</td>"
                f"<td>{_fmt_number(base_tokens, '.0f')}</td>"
                "</tr>"
            )
        parts.append("</tbody></table>")
    warnings = benchmark.get("warnings") or []
    if warnings:
        parts.append("<h3>Warnings</h3><ul>" + "".join(f"<li>{_esc(item)}</li>" for item in warnings) + "</ul>")
    return "\n".join(parts)


def _render_previous_eval(previous: dict[str, Any] | None) -> str:
    if not previous:
        return ""
    parts = ['<details class="previous"><summary>Previous iteration outputs and feedback</summary>']
    for config in ("with_skill", "baseline"):
        parts.append(f"<h4>{_esc(config)}</h4>")
        parts.append(_render_outputs(previous.get(config, {}).get("outputs", [])))
        parts.append(_render_grading(previous.get(config, {}).get("grading"), previous.get(config, {}).get("timing")))
    previous_feedback = previous.get("feedback", "")
    if previous_feedback:
        parts.append(f"<p class=\"meta\">Previous feedback: {_esc(previous_feedback)}</p>")
    parts.append("</details>")
    return "\n".join(parts)


def render_html(data: dict[str, Any], benchmark: dict[str, Any] | None, previous: dict[str, Any] | None, skill_name: str) -> str:
    previous_by_id = {item["eval_id"]: item for item in (previous or {}).get("evals", [])}
    current_feedback = {}
    for review in data.get("feedback", []):
        if isinstance(review, dict) and review.get("eval_id") is not None:
            current_feedback[review["eval_id"]] = review.get("feedback", "")
    previous_feedback_by_id = {}
    for review in (previous or {}).get("feedback", []):
        if isinstance(review, dict) and review.get("eval_id") is not None:
            previous_feedback_by_id[review["eval_id"]] = review.get("feedback", "")
    panels: list[str] = []
    for index, eval_item in enumerate(data.get("evals", [])):
        eval_id = eval_item["eval_id"]
        previous_item = previous_by_id.get(eval_id)
        if previous_item and eval_id in previous_feedback_by_id:
            previous_item = dict(previous_item)
            previous_item["feedback"] = previous_feedback_by_id[eval_id]
        hidden = "" if index == 0 else " hidden"
        panels.append(
            f'<section class="eval-panel" data-index="{index}"{hidden}>'
            f"<h2>{_esc(eval_item['eval_name'])} (eval-{_esc(eval_id)})</h2>"
            f"<h3>Prompt</h3><pre class=\"prompt\">{_esc(eval_item.get('prompt', ''))}</pre>"
            f"<h3>Expected output</h3><p>{_esc(eval_item.get('expected_output', ''))}</p>"
            f"<h3>Assertions</h3><ul>{''.join(f'<li>{_esc(item)}</li>' for item in eval_item.get('assertions', []))}</ul>"
            f"<h3>with_skill</h3>{_render_outputs(eval_item['with_skill'].get('outputs', []))}"
            f"{_render_grading(eval_item['with_skill'].get('grading'), eval_item['with_skill'].get('timing'))}"
            f"<h3>baseline</h3>{_render_outputs(eval_item['baseline'].get('outputs', []))}"
            f"{_render_grading(eval_item['baseline'].get('grading'), eval_item['baseline'].get('timing'))}"
            f"{_render_previous_eval(previous_item)}"
            f"<h3>Feedback</h3>"
            f'<textarea data-eval-id="{_esc(eval_id)}" data-eval-name="{_esc(eval_item["eval_name"])}" '
            f'data-run-id="eval-{_esc(eval_id)}" rows="4" placeholder="What should change?">'
            f"{_esc(current_feedback.get(eval_id, ''))}</textarea>"
            "</section>"
        )
    feedback_meta = " · ".join(f"{_esc(item['eval_name'])}: {_esc(item.get('feedback', ''))}" for item in data.get("feedback", []) if item.get("feedback"))
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Skill Eval Review — {_esc(skill_name)}</title>
<style>
:root {{ color-scheme: light; --ink: #1c1b18; --muted: #6b675f; --line: #d9d4c8; --bg: #f7f5ef; --card: #ffffff; --pass: #1d6b3a; --fail: #9b2c2c; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; color: var(--ink); background: var(--bg); }}
header {{ padding: 20px 24px; border-bottom: 1px solid var(--line); background: var(--card); }}
h1 {{ margin: 0 0 8px; font-size: 22px; }}
h2 {{ margin-top: 0; }}
h3 {{ margin: 18px 0 6px; font-size: 15px; text-transform: uppercase; letter-spacing: .04em; color: var(--muted); }}
h4 {{ margin: 12px 0 4px; font-size: 13px; }}
.tabs {{ display: flex; gap: 8px; margin-top: 12px; }}
.tab {{ border: 1px solid var(--line); background: var(--bg); padding: 6px 12px; border-radius: 6px; cursor: pointer; }}
.tab[aria-selected="true"] {{ background: var(--ink); color: #fff; border-color: var(--ink); }}
main {{ max-width: 1000px; margin: 0 auto; padding: 20px 24px 48px; }}
.card {{ background: var(--card); border: 1px solid var(--line); border-radius: 8px; padding: 16px 18px; margin-bottom: 16px; }}
.nav {{ display: flex; align-items: center; gap: 10px; margin-bottom: 12px; }}
button {{ font: inherit; border: 1px solid var(--line); background: var(--card); padding: 6px 12px; border-radius: 6px; cursor: pointer; }}
button:hover {{ border-color: var(--ink); }}
pre {{ white-space: pre-wrap; overflow-wrap: anywhere; background: #f4f2eb; border: 1px solid var(--line); border-radius: 6px; padding: 10px; margin: 6px 0; font-size: 13px; }}
.prompt {{ background: #eef3ee; }}
.muted, .meta {{ color: var(--muted); font-size: 13px; }}
.expectations {{ list-style: none; padding: 0; margin: 6px 0; }}
.expectations li {{ border-left: 4px solid var(--line); padding: 6px 10px; margin: 6px 0; background: #faf9f5; }}
.expectations li.pass {{ border-color: var(--pass); }}
.expectations li.fail {{ border-color: var(--fail); }}
.evidence {{ color: var(--muted); font-size: 13px; margin-top: 3px; }}
textarea {{ width: 100%; font: inherit; border: 1px solid var(--line); border-radius: 6px; padding: 8px; }}
table {{ border-collapse: collapse; width: 100%; margin: 8px 0 16px; font-size: 14px; }}
th, td {{ border: 1px solid var(--line); padding: 6px 8px; text-align: left; vertical-align: top; }}
th {{ background: #f1efe7; }}
details.previous {{ margin-top: 14px; border: 1px dashed var(--line); padding: 8px 10px; border-radius: 6px; }}
details summary {{ cursor: pointer; font-weight: 600; }}
img {{ max-width: 100%; border: 1px solid var(--line); border-radius: 4px; }}
</style>
</head>
<body>
<header>
<h1>Skill Eval Review: {_esc(skill_name)}</h1>
<div class="meta">Iteration: {_esc(data.get('name', ''))} · Eval count: {len(data.get('evals', []))}</div>
<div class="tabs" role="tablist">
<button class="tab" role="tab" aria-selected="true" data-tab="outputs">Outputs</button>
<button class="tab" role="tab" aria-selected="false" data-tab="benchmark">Benchmark</button>
</div>
</header>
<main>
<section class="tab-pane" data-pane="outputs">
<div class="nav">
<button data-action="prev">← Previous</button>
<span id="eval-position" class="meta"></span>
<button data-action="next">Next →</button>
<button id="export-feedback" type="button">Export feedback.json</button>
</div>
{''.join(panels) if panels else '<p class="muted">No eval directories found.</p>'}
<p class="meta">Existing feedback: {feedback_meta if feedback_meta else 'none'}</p>
</section>
<section class="tab-pane" data-pane="benchmark" hidden>
<div class="card">{_render_benchmark(benchmark)}</div>
</section>
</main>
<script>
(function () {{
  var tabs = Array.prototype.slice.call(document.querySelectorAll('.tab'));
  var panes = Array.prototype.slice.call(document.querySelectorAll('.tab-pane'));
  function showTab(name) {{
    tabs.forEach(function (tab) {{
      tab.setAttribute('aria-selected', tab.getAttribute('data-tab') === name ? 'true' : 'false');
    }});
    panes.forEach(function (pane) {{
      pane.hidden = pane.getAttribute('data-pane') !== name;
    }});
  }}
  tabs.forEach(function (tab) {{
    tab.addEventListener('click', function () {{ showTab(tab.getAttribute('data-tab')); }});
  }});
  var panels = Array.prototype.slice.call(document.querySelectorAll('.eval-panel'));
  var position = document.getElementById('eval-position');
  var current = 0;
  function showPanel(index) {{
    if (!panels.length) {{ if (position) position.textContent = 'No evals'; return; }}
    current = Math.max(0, Math.min(panels.length - 1, index));
    panels.forEach(function (panel, panelIndex) {{ panel.hidden = panelIndex !== current; }});
    if (position) position.textContent = (current + 1) + ' / ' + panels.length;
  }}
  document.querySelectorAll('[data-action="prev"]').forEach(function (button) {{
    button.addEventListener('click', function () {{ showPanel(current - 1); }});
  }});
  document.querySelectorAll('[data-action="next"]').forEach(function (button) {{
    button.addEventListener('click', function () {{ showPanel(current + 1); }});
  }});
  var exportButton = document.getElementById('export-feedback');
  if (exportButton) {{
    exportButton.addEventListener('click', function () {{
      var reviews = [];
      document.querySelectorAll('textarea[data-eval-id]').forEach(function (area) {{
        var value = area.value.trim();
        if (!value) return;
        reviews.push({{
          eval_id: Number(area.getAttribute('data-eval-id')),
          eval_name: area.getAttribute('data-eval-name'),
          run_id: area.getAttribute('data-run-id'),
          feedback: value,
          timestamp: new Date().toISOString()
        }});
      }});
      var payload = {{ status: 'complete', reviews: reviews }};
      var blob = new Blob([JSON.stringify(payload, null, 2)], {{ type: 'application/json' }});
      var url = URL.createObjectURL(blob);
      var link = document.createElement('a');
      link.href = url;
      link.download = 'feedback.json';
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(function () {{ URL.revokeObjectURL(url); }}, 1000);
    }});
  }}
  showPanel(0);
}})();
</script>
</body>
</html>
"""


def generate_review(
    iteration_dir: Path,
    output_path: Path | None = None,
    skill_name: str | None = None,
    benchmark_path: Path | None = None,
    previous_workspace: Path | None = None,
) -> Path:
    iteration_dir = iteration_dir.resolve()
    if not iteration_dir.is_dir():
        raise ValueError(f"iteration directory not found: {iteration_dir}")
    data = _load_iteration(iteration_dir)
    benchmark_file = benchmark_path or (iteration_dir / "benchmark.json")
    benchmark = _read_json(benchmark_file) if benchmark_file.is_file() else None
    if skill_name is None:
        if isinstance(benchmark, dict) and benchmark.get("skill_name"):
            skill_name = str(benchmark["skill_name"])
        else:
            skill_name = (benchmark_file.parent.parent.name or "skill").removesuffix("-workspace")
    previous = None
    if previous_workspace is not None:
        previous_dir = _resolve_previous(Path(previous_workspace), iteration_dir)
        if previous_dir is not None:
            previous = _load_iteration(previous_dir)
    output_path = (output_path or (iteration_dir / "review.html")).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(render_html(data, benchmark, previous, skill_name), encoding="utf-8")
    return output_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate a static offline HTML review packet.")
    parser.add_argument("iteration_dir", help="iteration-<N> directory")
    parser.add_argument("--output", default=None, help="Output HTML path (default: <iteration>/review.html)")
    parser.add_argument("--skill-name", default=None, help="Skill name shown in the viewer")
    parser.add_argument("--benchmark", default=None, help="Path to benchmark.json (default: <iteration>/benchmark.json)")
    parser.add_argument("--previous-workspace", default=None, help="Previous iteration directory or workspace root")
    args = parser.parse_args(argv)
    try:
        output = generate_review(
            Path(args.iteration_dir),
            output_path=Path(args.output) if args.output else None,
            skill_name=args.skill_name,
            benchmark_path=Path(args.benchmark) if args.benchmark else None,
            previous_workspace=Path(args.previous_workspace) if args.previous_workspace else None,
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
