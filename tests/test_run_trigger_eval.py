import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "skills" / "guardrails" / "skill-evals" / "scripts" / "run_trigger_eval.py"
SPEC = importlib.util.spec_from_file_location("run_trigger_eval", MODULE_PATH)
run_trigger_eval = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = run_trigger_eval
assert SPEC.loader is not None
SPEC.loader.exec_module(run_trigger_eval)


def make_queries():
    return [
        {"id": 1, "query": "Write a new agent skill for release notes.", "should_trigger": True},
        {"id": 2, "query": "Review this SKILL.md for bloat.", "should_trigger": True},
        {"id": 3, "query": "Audit our skill folder for missing limits.", "should_trigger": True},
        {"id": 4, "query": "Create a skill that summarizes changes.", "should_trigger": True},
        {"id": 5, "query": "Improve an existing skill description.", "should_trigger": True},
        {"id": 6, "query": "Why is this skill verbose and ignored?", "should_trigger": True},
        {"id": 7, "query": "Fix my Docker compose file.", "should_trigger": False},
        {"id": 8, "query": "Summarize today's meeting notes.", "should_trigger": False},
        {"id": 9, "query": "Benchmark this Python loop.", "should_trigger": False},
        {"id": 10, "query": "What time is the release meeting?", "should_trigger": False},
        {"id": 11, "query": "Add a new husky pre-commit hook.", "should_trigger": False},
        {"id": 12, "query": "Explain why this regex fails.", "should_trigger": False},
    ]


class TriggerEvalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.skill = self.root / "demo-skill"
        self.skill.mkdir()
        (self.skill / "SKILL.md").write_text(
            "---\nname: demo-skill\ndescription: >-\n  Demo skill trigger description.\n  Use when testing.\n---\n\n# Demo\n",
            encoding="utf-8",
        )
        self.queries_path = self.root / "trigger_queries.json"
        self.queries_path.write_text(
            json.dumps({"skill_name": "demo-skill", "queries": make_queries()}), encoding="utf-8"
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_parse_skill_description_and_errors(self):
        name, description = run_trigger_eval.parse_skill_md(self.skill)
        self.assertEqual(name, "demo-skill")
        self.assertEqual(description, "Demo skill trigger description. Use when testing.")
        missing = self.root / "missing-skill"
        missing.mkdir()
        with self.assertRaises(ValueError):
            run_trigger_eval.parse_skill_md(missing)
        (missing / "SKILL.md").write_text("---\nname: missing-skill\n---\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            run_trigger_eval.parse_skill_md(missing)

    def test_load_queries_validation_and_bare_list(self):
        skill_name, queries = run_trigger_eval.load_queries(self.queries_path)
        self.assertEqual(skill_name, "demo-skill")
        self.assertEqual(len(queries), 12)
        self.assertEqual(queries[0]["id"], 1)
        bare = self.root / "bare.json"
        bare.write_text(json.dumps([{"query": "hello", "should_trigger": False}]), encoding="utf-8")
        name, loaded = run_trigger_eval.load_queries(bare)
        self.assertIsNone(name)
        self.assertEqual(loaded[0]["id"], 1)
        for payload in (
            [],
            {"queries": []},
            {"queries": [{"query": "", "should_trigger": True}]},
            {"queries": [{"query": "x", "should_trigger": "yes"}]},
            {"queries": [{"id": 1, "query": "x", "should_trigger": True}, {"id": 1, "query": "y", "should_trigger": False}]},
        ):
            path = self.root / "bad-queries.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(ValueError):
                run_trigger_eval.load_queries(path)

    def test_split_is_stratified_deterministic_and_disjoint(self):
        _, queries = run_trigger_eval.load_queries(self.queries_path)
        train, test = run_trigger_eval.split_queries(queries, holdout=0.4, seed=42)
        self.assertEqual(len(test), 4)
        self.assertEqual(len(train), 8)
        self.assertEqual(sum(1 for item in test if item["should_trigger"]), 2)
        self.assertEqual(sum(1 for item in test if not item["should_trigger"]), 2)
        self.assertFalse({item["id"] for item in train} & {item["id"] for item in test})
        self.assertEqual({item["id"] for item in train + test}, {item["id"] for item in queries})
        train_again, test_again = run_trigger_eval.split_queries(queries, holdout=0.4, seed=42)
        self.assertEqual([item["id"] for item in train], [item["id"] for item in train_again])
        self.assertEqual([item["id"] for item in test], [item["id"] for item in test_again])
        all_train, empty_test = run_trigger_eval.split_queries(queries, holdout=0)
        self.assertEqual(len(all_train), 12)
        self.assertEqual(empty_test, [])
        small = [item for item in queries if item["should_trigger"]][:1] + [
            item for item in queries if not item["should_trigger"]
        ][:1]
        with self.assertRaises(ValueError):
            run_trigger_eval.split_queries(small)
        with self.assertRaises(ValueError):
            run_trigger_eval.split_queries(queries, holdout=1)

    def test_dry_run_creates_plan_and_cli(self):
        workspace = self.root / "trigger-workspace"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run_trigger_eval.main(
                [
                    "--skill-path",
                    str(self.skill),
                    "--queries",
                    str(self.queries_path),
                    "--workspace",
                    str(workspace),
                    "--adapter",
                    "dry-run",
                ]
            )
        self.assertEqual(code, 0)
        summary = json.loads(out.getvalue())
        self.assertEqual(summary["adapter"], "dry-run")
        self.assertEqual(summary["train_count"], 8)
        self.assertEqual(summary["test_count"], 4)
        plan = json.loads((workspace / "trigger_plan.json").read_text(encoding="utf-8"))
        self.assertEqual(plan["skill_name"], "demo-skill")
        self.assertEqual(plan["description"], "Demo skill trigger description. Use when testing.")
        self.assertEqual(plan["runs_per_query"], 3)
        markdown = (workspace / "trigger_plan.md").read_text(encoding="utf-8")
        self.assertIn("# Trigger Eval Plan: demo-skill", markdown)
        self.assertIn("## Train queries (8)", markdown)
        self.assertIn("## Test queries (4)", markdown)
        self.assertIn("Do not reveal expected should_trigger labels", plan["execution_contract"]["prompt"])

    def test_cli_mismatch_and_missing_cli_error(self):
        mismatch = self.root / "mismatch.json"
        mismatch.write_text(
            json.dumps({"skill_name": "other-skill", "queries": make_queries()}), encoding="utf-8"
        )
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = run_trigger_eval.main(
                [
                    "--skill-path",
                    str(self.skill),
                    "--queries",
                    str(mismatch),
                    "--workspace",
                    str(self.root / "w"),
                    "--adapter",
                    "dry-run",
                ]
            )
        self.assertEqual(code, 1)
        self.assertIn("does not match", err.getvalue())

        original_which = run_trigger_eval.shutil.which
        try:
            run_trigger_eval.shutil.which = lambda name: None
            with self.assertRaises(RuntimeError) as context:
                run_trigger_eval.ClaudeCodeAdapter().run_query("demo-skill", "desc", "query")
            self.assertIn("Claude CLI not found", str(context.exception))
        finally:
            run_trigger_eval.shutil.which = original_which

    def test_claude_adapter_parses_mocked_stream(self):
        marker = "demo-skill-trigger-abc123"
        skill_stream = [
            json.dumps(
                {
                    "type": "stream_event",
                    "event": {
                        "type": "content_block_start",
                        "content_block": {"type": "tool_use", "name": "Skill"},
                    },
                }
            ),
            json.dumps(
                {
                    "type": "stream_event",
                    "event": {
                        "type": "content_block_delta",
                        "delta": {
                            "type": "input_json_delta",
                            "partial_json": '{"skill": "demo-skill-trigger-',
                        },
                    },
                }
            ),
            json.dumps(
                {
                    "type": "stream_event",
                    "event": {
                        "type": "content_block_delta",
                        "delta": {"type": "input_json_delta", "partial_json": 'abc123"}'},
                    },
                }
            ),
        ]
        parser = run_trigger_eval.TriggerStreamParser(marker)
        results = [parser.feed(line) for line in skill_stream]
        self.assertIsNone(results[0])
        self.assertIsNone(results[1])
        self.assertIs(results[2], True)

        read_parser = run_trigger_eval.TriggerStreamParser(marker)
        read_line = json.dumps(
            {
                "type": "assistant",
                "message": {
                    "content": [
                        {"type": "tool_use", "name": "Read", "input": {"file_path": f"/tmp/{marker}.md"}}
                    ]
                },
            }
        )
        self.assertIs(read_parser.feed(read_line), True)

        non_skill = run_trigger_eval.TriggerStreamParser(marker)
        bash_line = json.dumps(
            {
                "type": "stream_event",
                "event": {
                    "type": "content_block_start",
                    "content_block": {"type": "tool_use", "name": "Bash"},
                },
            }
        )
        self.assertIs(non_skill.feed(bash_line), False)
        self.assertIs(
            run_trigger_eval.TriggerStreamParser(marker).feed(json.dumps({"type": "result"})),
            False,
        )

    def test_claude_adapter_with_mocked_process(self):
        marker = "demo-skill-trigger-deadbeef"
        stream = "\n".join(
            [
                json.dumps(
                    {
                        "type": "stream_event",
                        "event": {
                            "type": "content_block_start",
                            "content_block": {"type": "tool_use", "name": "Skill"},
                        },
                    }
                ),
                json.dumps(
                    {
                        "type": "stream_event",
                        "event": {
                            "type": "content_block_delta",
                            "delta": {
                                "type": "input_json_delta",
                                "partial_json": json.dumps({"skill": marker}),
                            },
                        },
                    }
                ),
                json.dumps({"type": "result"}),
            ]
        ) + "\n"

        class FakeProcess:
            def __init__(self, payload, returncode=0, stderr=b""):
                self.stdout = io.BytesIO(payload.encode("utf-8"))
                self.stderr = io.BytesIO(stderr)
                self.returncode = returncode

            def poll(self):
                return self.returncode

            def wait(self, timeout=None):
                return self.returncode

            def kill(self):
                self.returncode = -9

        original_which = run_trigger_eval.shutil.which
        original_popen = run_trigger_eval.subprocess.Popen
        original_uuid = run_trigger_eval.uuid.uuid4
        try:
            run_trigger_eval.shutil.which = lambda name: "/usr/bin/claude"
            run_trigger_eval.uuid.uuid4 = lambda: types.SimpleNamespace(hex="deadbeef")
            run_trigger_eval.subprocess.Popen = lambda *args, **kwargs: FakeProcess(stream)
            self.assertTrue(
                run_trigger_eval.ClaudeCodeAdapter().run_query("demo-skill", "desc", "query", timeout=5)
            )

            run_trigger_eval.subprocess.Popen = lambda *args, **kwargs: FakeProcess(
                "", returncode=1, stderr=b"not authenticated"
            )
            with self.assertRaises(RuntimeError) as context:
                run_trigger_eval.ClaudeCodeAdapter().run_query("demo-skill", "desc", "query", timeout=5)
            self.assertIn("authenticated", str(context.exception))
        finally:
            run_trigger_eval.shutil.which = original_which
            run_trigger_eval.subprocess.Popen = original_popen
            run_trigger_eval.uuid.uuid4 = original_uuid

    def test_run_claude_normalizes_results(self):
        workspace = self.root / "claude-workspace"
        queries = [
            {"id": 1, "query": "yes query", "should_trigger": True},
            {"id": 2, "query": "no query", "should_trigger": False},
        ]
        calls = []

        def fake_run_query(self, skill_name, description, query, timeout=30, model=None):
            calls.append(query)
            if query.startswith("yes"):
                return True
            return False

        original = run_trigger_eval.ClaudeCodeAdapter.run_query
        try:
            run_trigger_eval.ClaudeCodeAdapter.run_query = fake_run_query
            summary = run_trigger_eval.run_claude(
                {
                    "skill_name": "demo-skill",
                    "description": "desc",
                    "queries": queries,
                    "workspace": str(workspace),
                    "runs_per_query": 2,
                    "trigger_threshold": 0.5,
                    "timeout": 5,
                    "model": None,
                }
            )
        finally:
            run_trigger_eval.ClaudeCodeAdapter.run_query = original
        self.assertEqual(summary["passed"], 2)
        self.assertEqual(summary["total"], 2)
        self.assertEqual(len(calls), 4)
        saved = json.loads((workspace / "trigger_results.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["summary"]["pass_rate"], 1.0)
        self.assertEqual(saved["results"][0]["trigger_rate"], 1.0)
        self.assertEqual(saved["results"][1]["trigger_rate"], 0.0)
        self.assertIn("dry-run", run_trigger_eval.ADAPTERS)
        self.assertIn("claude", run_trigger_eval.ADAPTERS)


if __name__ == "__main__":
    unittest.main()
