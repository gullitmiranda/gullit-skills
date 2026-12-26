import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "skills" / "guardrails" / "skill-evals" / "scripts" / "init_eval_workspace.py"
SPEC = importlib.util.spec_from_file_location("init_eval_workspace", MODULE_PATH)
init_eval_workspace = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = init_eval_workspace
assert SPEC.loader is not None
SPEC.loader.exec_module(init_eval_workspace)


class InitEvalWorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.skill = self.root / "demo-skill"
        self.skill.mkdir()
        (self.skill / "SKILL.md").write_text(
            "---\nname: demo-skill\ndescription: Demo skill. Use when testing.\n---\n\n# Demo\n",
            encoding="utf-8",
        )
        self.evals = {
            "skill_name": "demo-skill",
            "evals": [
                {
                    "id": 0,
                    "name": "first-eval",
                    "prompt": "Do the first task.",
                    "expected_output": "Expected first output",
                    "assertions": ["Output exists"],
                    "files": ["input.txt"],
                },
                {
                    "id": 2,
                    "prompt": "Do the second task.",
                    "expected_output": "Expected second output",
                },
            ],
        }
        (self.skill / "evals").mkdir()
        (self.skill / "evals" / "evals.json").write_text(json.dumps(self.evals), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_init_creates_layout_and_metadata(self):
        workspace = self.root / "workspace"
        summary = init_eval_workspace.init_workspace(self.skill, None, workspace)
        self.assertEqual(summary["iteration"], 1)
        self.assertEqual(summary["skill_name"], "demo-skill")
        iteration_dir = workspace / "iteration-1"
        for eval_id, name in ((0, "first-eval"), (2, "eval-2")):
            eval_dir = iteration_dir / f"eval-{eval_id}"
            self.assertTrue((eval_dir / "with_skill" / "outputs").is_dir())
            self.assertTrue((eval_dir / "baseline" / "outputs").is_dir())
            metadata = json.loads((eval_dir / "eval_metadata.json").read_text(encoding="utf-8"))
            self.assertEqual(metadata["eval_id"], eval_id)
            self.assertEqual(metadata["eval_name"], name)
            self.assertIsInstance(metadata["assertions"], list)
            self.assertIsInstance(metadata["files"], list)

    def test_auto_increment_and_explicit_iteration(self):
        workspace = self.root / "workspace"
        init_eval_workspace.init_workspace(self.skill, None, workspace)
        summary = init_eval_workspace.init_workspace(self.skill, None, workspace)
        self.assertEqual(summary["iteration"], 2)
        summary = init_eval_workspace.init_workspace(self.skill, None, workspace, iteration=5)
        self.assertEqual(summary["iteration"], 5)
        self.assertTrue((workspace / "iteration-5" / "eval-0").is_dir())

    def test_refuses_non_empty_existing_iteration(self):
        workspace = self.root / "workspace"
        init_eval_workspace.init_workspace(self.skill, None, workspace)
        with self.assertRaises(ValueError):
            init_eval_workspace.init_workspace(self.skill, None, workspace, iteration=1)

    def test_invalid_evals_are_rejected(self):
        workspace = self.root / "workspace"
        bad_cases = [
            {"evals": []},
            {"evals": [{"id": "x", "prompt": "Hi"}]},
            {"evals": [{"id": 1, "prompt": "A"}, {"id": 1, "prompt": "B"}]},
            {"evals": [{"id": 1, "prompt": " "}]},
            {"evals": [{"id": 1, "prompt": "A", "assertions": "not-list"}]},
            {"evals": "not-list"},
            [],
        ]
        for index, payload in enumerate(bad_cases):
            path = self.root / f"bad-{index}.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(ValueError):
                init_eval_workspace.init_workspace(self.skill, path, workspace)

    def test_invalid_skill_and_missing_evals(self):
        workspace = self.root / "workspace"
        with self.assertRaises(ValueError):
            init_eval_workspace.init_workspace(self.root / "missing", None, workspace)
        with self.assertRaises(ValueError):
            init_eval_workspace.init_workspace(self.skill, self.root / "missing.json", workspace)

    def test_cli_outputs_summary_and_errors(self):
        workspace = self.root / "workspace"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = init_eval_workspace.main(
                [
                    "--skill-path",
                    str(self.skill),
                    "--workspace",
                    str(workspace),
                    "--iteration",
                    "3",
                ]
            )
        self.assertEqual(code, 0)
        summary = json.loads(out.getvalue())
        self.assertEqual(summary["iteration"], 3)
        self.assertTrue((workspace / "iteration-3" / "eval-0" / "eval_metadata.json").is_file())

        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = init_eval_workspace.main(
                ["--skill-path", str(self.root / "missing"), "--workspace", str(workspace)]
            )
        self.assertEqual(code, 1)
        self.assertIn("error:", err.getvalue())


if __name__ == "__main__":
    unittest.main()
