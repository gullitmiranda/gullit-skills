import contextlib
import importlib.util
import io
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "skills" / "guardrails" / "skill-evals" / "scripts" / "aggregate_benchmark.py"
SPEC = importlib.util.spec_from_file_location("aggregate_benchmark", MODULE_PATH)
aggregate_benchmark = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = aggregate_benchmark
assert SPEC.loader is not None
SPEC.loader.exec_module(aggregate_benchmark)


class AggregateBenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.workspace = self.root / "demo-skill-workspace"
        self.iteration = self.workspace / "iteration-2"

    def tearDown(self):
        self.tmp.cleanup()

    def write_run(self, eval_id, eval_name, config, passed, total, tokens, seconds, run_dir=None):
        eval_dir = self.iteration / f"eval-{eval_id}"
        eval_dir.mkdir(parents=True, exist_ok=True)
        metadata = {"eval_id": eval_id, "eval_name": eval_name, "prompt": "p"}
        (eval_dir / "eval_metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
        target = run_dir or (eval_dir / config)
        if run_dir is not None:
            target = eval_dir / config / run_dir
        target.mkdir(parents=True, exist_ok=True)
        expectations = [
            {"text": f"assertion {index}", "passed": index < passed, "evidence": "e"}
            for index in range(total)
        ]
        grading = {
            "eval_id": eval_id,
            "eval_name": eval_name,
            "configuration": config,
            "expectations": expectations,
        }
        timing = {"total_tokens": tokens, "total_duration_seconds": seconds}
        (target / "grading.json").write_text(json.dumps(grading), encoding="utf-8")
        (target / "timing.json").write_text(json.dumps(timing), encoding="utf-8")

    def test_aggregate_computes_stats_and_delta(self):
        self.write_run(0, "first", "with_skill", 2, 2, 1000, 10)
        self.write_run(0, "first", "baseline", 1, 2, 500, 12)
        self.write_run(1, "second", "with_skill", 1, 2, 3000, 20)
        self.write_run(1, "second", "baseline", 0, 2, 1500, 18)
        benchmark = aggregate_benchmark.aggregate(self.iteration)
        self.assertEqual(benchmark["skill_name"], "demo-skill")
        self.assertEqual(benchmark["iteration"], 2)
        with_stats = benchmark["configurations"]["with_skill"]
        self.assertAlmostEqual(with_stats["pass_rate"]["mean"], 0.75)
        self.assertAlmostEqual(with_stats["pass_rate"]["stddev"], 0.3536, places=4)
        self.assertAlmostEqual(with_stats["pass_rate"]["min"], 0.5)
        self.assertAlmostEqual(with_stats["pass_rate"]["max"], 1.0)
        self.assertEqual(with_stats["pass_rate"]["count"], 2)
        self.assertAlmostEqual(with_stats["time_seconds"]["mean"], 15.0)
        self.assertAlmostEqual(with_stats["time_seconds"]["stddev"], 7.0711, places=4)
        self.assertAlmostEqual(with_stats["tokens"]["mean"], 2000.0)
        self.assertAlmostEqual(with_stats["tokens"]["stddev"], 1414.2136, places=4)
        base_stats = benchmark["configurations"]["baseline"]
        self.assertAlmostEqual(base_stats["pass_rate"]["mean"], 0.25)
        self.assertAlmostEqual(base_stats["time_seconds"]["mean"], 15.0)
        self.assertAlmostEqual(base_stats["tokens"]["mean"], 1000.0)
        self.assertAlmostEqual(benchmark["delta"]["pass_rate"], 0.5)
        self.assertAlmostEqual(benchmark["delta"]["time_seconds"], 0.0)
        self.assertAlmostEqual(benchmark["delta"]["tokens"], 1000.0)
        self.assertEqual(len(benchmark["evals"]), 2)
        first = benchmark["evals"][0]
        self.assertEqual(first["with_skill"]["runs"], 1)
        self.assertAlmostEqual(first["delta"]["pass_rate"], 0.5)

    def test_run_directory_layout_and_missing_config_warning(self):
        self.write_run(0, "first", "with_skill", 2, 2, 1000, 10, run_dir="run-1")
        self.write_run(0, "first", "with_skill", 1, 2, 3000, 20, run_dir="run-2")
        benchmark = aggregate_benchmark.aggregate(self.iteration, skill_name="explicit-name")
        self.assertEqual(benchmark["skill_name"], "explicit-name")
        with_stats = benchmark["configurations"]["with_skill"]
        self.assertAlmostEqual(with_stats["pass_rate"]["mean"], 0.75)
        self.assertEqual(with_stats["pass_rate"]["count"], 2)
        self.assertIsNone(benchmark["delta"]["pass_rate"])
        self.assertTrue(any("missing baseline" in warning for warning in benchmark["warnings"]))
        self.assertIsNone(benchmark["evals"][0]["delta"]["pass_rate"])

    def test_missing_timing_warning_and_empty_file(self):
        eval_dir = self.iteration / "eval-0"
        (eval_dir / "with_skill").mkdir(parents=True)
        (eval_dir / "baseline").mkdir(parents=True)
        grading = {"expectations": [{"text": "a", "passed": True, "evidence": "e"}]}
        for config in ("with_skill", "baseline"):
            (eval_dir / config / "grading.json").write_text(json.dumps(grading), encoding="utf-8")
        benchmark = aggregate_benchmark.aggregate(self.iteration)
        self.assertTrue(any("missing timing.json" in warning for warning in benchmark["warnings"]))
        self.assertEqual(benchmark["configurations"]["with_skill"]["tokens"]["mean"], 0.0)

        empty = self.root / "empty-workspace" / "iteration-1"
        empty.mkdir(parents=True)
        with self.assertRaises(ValueError):
            aggregate_benchmark.aggregate(empty)

    def test_write_markdown_and_cli(self):
        self.write_run(0, "first", "with_skill", 1, 1, 1000, 10)
        self.write_run(0, "first", "baseline", 0, 1, 500, 12)
        output = aggregate_benchmark.write_benchmark(self.iteration, output_dir=self.iteration)
        self.assertEqual(output.name, "benchmark.json")
        benchmark = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(benchmark["skill_name"], "demo-skill")
        markdown = (self.iteration / "benchmark.md").read_text(encoding="utf-8")
        self.assertIn("# Benchmark: demo-skill (iteration 2)", markdown)
        self.assertIn("| pass_rate |", markdown)
        self.assertIn("first", markdown)
        self.assertTrue(math.isclose(benchmark["delta"]["pass_rate"], 1.0))

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = aggregate_benchmark.main([str(self.iteration), "--skill-name", "cli-skill"])
        self.assertEqual(code, 0)
        self.assertIn("benchmark.json", out.getvalue())
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = aggregate_benchmark.main([str(self.root / "missing")])
        self.assertEqual(code, 1)
        self.assertIn("error:", err.getvalue())


if __name__ == "__main__":
    unittest.main()
