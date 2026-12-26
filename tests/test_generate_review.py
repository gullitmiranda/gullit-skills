import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "skills" / "guardrails" / "skill-evals" / "scripts" / "generate_review.py"
SPEC = importlib.util.spec_from_file_location("generate_review", MODULE_PATH)
generate_review_module = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = generate_review_module
assert SPEC.loader is not None
SPEC.loader.exec_module(generate_review_module)


class GenerateReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.workspace = self.root / "demo-skill-workspace"
        self.iteration = self.workspace / "iteration-2"
        self.previous = self.workspace / "iteration-1"
        self.write_iteration(self.iteration, "Current <output>", review="Current feedback")
        self.write_iteration(self.previous, "Previous output", review="Previous feedback")
        self.benchmark = {
            "skill_name": "demo-skill",
            "iteration": 2,
            "generated_at": "2026-01-01T00:00:00Z",
            "configurations": {
                "with_skill": {
                    "pass_rate": {"mean": 1.0, "stddev": 0.0, "min": 1.0, "max": 1.0, "count": 1},
                    "time_seconds": {"mean": 10.0, "stddev": 0.0, "min": 10.0, "max": 10.0, "count": 1},
                    "tokens": {"mean": 1000.0, "stddev": 0.0, "min": 1000.0, "max": 1000.0, "count": 1},
                },
                "baseline": {
                    "pass_rate": {"mean": 0.0, "stddev": 0.0, "min": 0.0, "max": 0.0, "count": 1},
                    "time_seconds": {"mean": 12.0, "stddev": 0.0, "min": 12.0, "max": 12.0, "count": 1},
                    "tokens": {"mean": 500.0, "stddev": 0.0, "min": 500.0, "max": 500.0, "count": 1},
                },
            },
            "delta": {"pass_rate": 1.0, "time_seconds": -2.0, "tokens": 500.0},
            "evals": [
                {
                    "eval_id": 0,
                    "eval_name": "first-eval",
                    "with_skill": {"pass_rate": 1.0, "time_seconds": 10.0, "tokens": 1000.0, "runs": 1},
                    "baseline": {"pass_rate": 0.0, "time_seconds": 12.0, "tokens": 500.0, "runs": 1},
                    "delta": {"pass_rate": 1.0, "time_seconds": -2.0, "tokens": 500.0},
                }
            ],
            "warnings": ["example warning"],
        }
        (self.iteration / "benchmark.json").write_text(json.dumps(self.benchmark), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def write_iteration(self, iteration_dir, with_output, review=""):
        eval_dir = iteration_dir / "eval-0"
        metadata = {
            "eval_id": 0,
            "eval_name": "first-eval",
            "prompt": "Do the task.",
            "expected_output": "Expected <result>",
            "assertions": ["Output exists", "Output mentions result"],
        }
        eval_dir.mkdir(parents=True, exist_ok=True)
        (eval_dir / "eval_metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
        for config in ("with_skill", "baseline"):
            outputs = eval_dir / config / "outputs"
            outputs.mkdir(parents=True, exist_ok=True)
            (outputs / "result.txt").write_text(with_output, encoding="utf-8")
            grading = {
                "eval_id": 0,
                "eval_name": "first-eval",
                "configuration": config,
                "expectations": [
                    {"text": "Output exists", "passed": config == "with_skill", "evidence": "result.txt"},
                    {"text": "Output mentions result", "passed": True, "evidence": "contains result"},
                ],
            }
            (eval_dir / config / "grading.json").write_text(json.dumps(grading), encoding="utf-8")
            (eval_dir / config / "timing.json").write_text(
                json.dumps({"total_tokens": 1000 if config == "with_skill" else 500, "duration_ms": 10000}),
                encoding="utf-8",
            )
        if review:
            (iteration_dir / "feedback.json").write_text(
                json.dumps(
                    {
                        "status": "complete",
                        "reviews": [
                            {
                                "eval_id": 0,
                                "eval_name": "first-eval",
                                "run_id": "eval-0",
                                "feedback": review,
                                "timestamp": "2026-01-01T00:00:00Z",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

    def test_generates_static_offline_html_with_both_tabs(self):
        output = generate_review_module.generate_review(self.iteration)
        self.assertEqual(output, (self.iteration / "review.html").resolve())
        text = output.read_text(encoding="utf-8")
        self.assertIn("Skill Eval Review: demo-skill", text)
        self.assertIn('data-tab="outputs"', text)
        self.assertIn('data-tab="benchmark"', text)
        self.assertIn("Current &lt;output&gt;", text)
        self.assertNotIn("Current <output>", text)
        self.assertIn("Expected &lt;result&gt;", text)
        self.assertIn("PASS", text)
        self.assertIn("FAIL", text)
        self.assertIn("Export feedback.json", text)
        self.assertIn("example warning", text)
        self.assertIn("Current feedback", text)
        self.assertIn("data-eval-id=\"0\"", text)
        for forbidden in ("http://", "https://", "fonts.googleapis", "cdn.", "<script src"):
            self.assertNotIn(forbidden, text)

    def test_previous_workspace_variants_and_previous_feedback(self):
        output = generate_review_module.generate_review(
            self.iteration, previous_workspace=self.workspace
        )
        text = output.read_text(encoding="utf-8")
        self.assertIn("Previous output", text)
        self.assertIn("Previous feedback", text)
        self.assertIn("Previous iteration outputs and feedback", text)

        previous_dir = generate_review_module._resolve_previous(self.previous, self.iteration)
        self.assertEqual(previous_dir, self.previous.resolve())

    def test_missing_benchmark_and_cli(self):
        (self.iteration / "benchmark.json").unlink()
        output = generate_review_module.generate_review(self.iteration, skill_name="cli-skill")
        text = output.read_text(encoding="utf-8")
        self.assertIn("No benchmark.json found", text)
        self.assertIn("Skill Eval Review: cli-skill", text)

        custom_output = self.root / "custom-review.html"
        with contextlib.redirect_stdout(io.StringIO()):
            code = generate_review_module.main(
                [
                    str(self.iteration),
                    "--output",
                    str(custom_output),
                    "--skill-name",
                    "cli-skill",
                ]
            )
        self.assertEqual(code, 0)
        self.assertTrue(custom_output.is_file())
        with contextlib.redirect_stderr(io.StringIO()):
            code = generate_review_module.main([str(self.root / "missing")])
        self.assertEqual(code, 1)

    def test_empty_iteration_still_renders(self):
        empty = self.root / "empty-workspace" / "iteration-1"
        empty.mkdir(parents=True)
        output = generate_review_module.generate_review(empty, skill_name="empty")
        text = output.read_text(encoding="utf-8")
        self.assertIn("No eval directories found", text)
        self.assertIn("No benchmark.json found", text)


if __name__ == "__main__":
    unittest.main()
