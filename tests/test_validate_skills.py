import contextlib
import importlib.util
import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "validate_skills.py"
SPEC = importlib.util.spec_from_file_location("validate_skills", MODULE_PATH)
validate_skills = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = validate_skills
assert SPEC.loader is not None
SPEC.loader.exec_module(validate_skills)


def write_skill(root: Path, name: str, frontmatter: str, body: str = "# Skill\n") -> Path:
    skill_dir = root / "skills" / name
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "SKILL.md").write_text(f"---\n{frontmatter}---\n\n{body}", encoding="utf-8")
    return skill_dir


class ValidateSkillTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def messages(self, issues):
        return "\n".join(issue.message for issue in issues)

    def test_valid_skill_passes(self):
        skill = write_skill(
            self.root,
            "demo-skill",
            "name: demo-skill\ndescription: >-\n  Do a useful task. Use when the user\n  asks for the task.\ndisable-model-invocation: true\n",
        )
        issues = validate_skills.validate_skill(skill, repo_root=self.root)
        self.assertEqual(issues, [])

    def test_block_scalars_and_quoted_values(self):
        skill = write_skill(
            self.root,
            "scalar-skill",
            'name: "scalar-skill"\ndescription: \'Use when testing: quoted values.\'\nmetadata:\n  owner: team\n  nested:\n    enabled: true\ncompatibility: "Requires python3"\n',
        )
        issues = validate_skills.validate_skill(skill, repo_root=self.root)
        self.assertEqual(issues, [])
        parsed = validate_skills.parse_frontmatter((skill / "SKILL.md").read_text(), skill / "SKILL.md")
        self.assertEqual(parsed.values["description"], "Use when testing: quoted values.")
        self.assertIn("owner: team", str(parsed.values["metadata"].lines))

    def test_literal_block_scalar_preserves_lines(self):
        skill = write_skill(
            self.root,
            "literal-skill",
            "name: literal-skill\ndescription: |\n  First line\n  Second line\n",
        )
        parsed = validate_skills.parse_frontmatter((skill / "SKILL.md").read_text(), skill / "SKILL.md")
        self.assertEqual(parsed.values["description"], "First line\nSecond line")

    def test_frontmatter_parse_errors(self):
        missing = self.root / "skills" / "missing" / "SKILL.md"
        missing.parent.mkdir(parents=True)
        missing.write_text("# no frontmatter\n", encoding="utf-8")
        issues = validate_skills.validate_skill(missing.parent, repo_root=self.root)
        self.assertEqual(issues[0].severity, "error")
        self.assertIn("missing opening", issues[0].message)

        skill = self.root / "skills" / "bad-yaml"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            "---\nname: bad-yaml\nname: duplicate\ndescription: x\n---\n", encoding="utf-8"
        )
        issues = validate_skills.validate_skill(skill, repo_root=self.root)
        self.assertIn("duplicate frontmatter key", self.messages(issues))

        (skill / "SKILL.md").write_text("---\nname: bad-yaml\ndescription: \"unterminated\n---\n", encoding="utf-8")
        issues = validate_skills.validate_skill(skill, repo_root=self.root)
        self.assertIn("invalid double-quoted scalar", self.messages(issues))

        (skill / "SKILL.md").write_text("---\nname: bad-yaml\ndescription: x\n\tbad: tab\n---\n", encoding="utf-8")
        issues = validate_skills.validate_skill(skill, repo_root=self.root)
        self.assertIn("tabs are not allowed", self.messages(issues))

    def test_name_description_and_allowlist_errors(self):
        skill = write_skill(
            self.root,
            "expected-dir",
            "name: Wrong_Name\ndescription: Use <placeholder> here.\nTODO: remove me\ncompatibility: "
            + "x" * 501
            + "\ndisable-model-invocation: maybe\n",
        )
        text = self.messages(validate_skills.validate_skill(skill, repo_root=self.root))
        self.assertIn("must be kebab-case", text)
        self.assertIn("must match directory", text)
        self.assertIn("description cannot contain", text)
        self.assertIn("unexpected frontmatter key 'TODO'", text)
        self.assertIn("compatibility is too long", text)
        self.assertIn("disable-model-invocation must be a boolean", text)

        long_desc = write_skill(
            self.root,
            "long-desc",
            "name: long-desc\ndescription: " + "x" * 1025 + "\n",
        )
        self.assertIn(
            "description is too long",
            self.messages(validate_skills.validate_skill(long_desc, repo_root=self.root)),
        )

        missing = self.root / "skills" / "missing-fields"
        missing.mkdir(parents=True)
        (missing / "SKILL.md").write_text("---\nname: missing-fields\n---\n", encoding="utf-8")
        self.assertIn(
            "missing required frontmatter key 'description'",
            self.messages(validate_skills.validate_skill(missing, repo_root=self.root)),
        )

    def test_relative_reference_checks(self):
        skill = write_skill(
            self.root,
            "links-skill",
            "name: links-skill\ndescription: Check links. Use when testing.\n",
            body=(
                "Read [notes](references/notes.md) and `scripts/check.py`.\n"
                "See [external](https://example.com/page) and [placeholder](URL).\n"
                "Installed path ~/.agents/skills/other/scripts/check.py is ignored.\n"
            ),
        )
        (skill / "references").mkdir()
        (skill / "references" / "notes.md").write_text("# Notes\n", encoding="utf-8")
        (skill / "scripts").mkdir()
        (skill / "scripts" / "check.py").write_text("print('ok')\n", encoding="utf-8")
        issues = validate_skills.validate_skill(skill, repo_root=self.root)
        self.assertEqual(issues, [])

        (skill / "SKILL.md").write_text(
            "---\nname: links-skill\ndescription: Check links. Use when testing.\n---\n\n"
            "Read [missing](references/nope.md) and `scripts/missing.py`.\n",
            encoding="utf-8",
        )
        issues = validate_skills.validate_skill(skill, repo_root=self.root)
        text = self.messages(issues)
        self.assertIn("references/nope.md", text)
        self.assertIn("scripts/missing.py", text)

        (skill / "SKILL.md").write_text(
            "---\nname: links-skill\ndescription: Check links. Use when testing.\n---\n\n"
            "Read [escape](../../../../etc/passwd) and [absolute](/etc/hosts).\n",
            encoding="utf-8",
        )
        text = self.messages(validate_skills.validate_skill(skill, repo_root=self.root))
        self.assertIn("escapes repository tree", text)
        self.assertIn("absolute/local path not allowed", text)

    def test_relative_reference_can_reach_sibling_inside_repo(self):
        sibling = write_skill(
            self.root,
            "sibling",
            "name: sibling\ndescription: Sibling skill. Use when testing.\n",
        )
        (sibling / "scripts").mkdir()
        (sibling / "scripts" / "tool.py").write_text("print('ok')\n", encoding="utf-8")
        skill = write_skill(
            self.root,
            "caller",
            "name: caller\ndescription: Caller skill. Use when testing.\n",
            body="Run `../sibling/scripts/tool.py`.\n",
        )
        issues = validate_skills.validate_skill(skill, repo_root=self.root)
        self.assertEqual(issues, [])

    def test_warnings_for_oversized_body_and_reference_without_toc(self):
        skill = write_skill(
            self.root,
            "warning-skill",
            "name: warning-skill\ndescription: Warning test. Use when testing.\n",
            body="\n".join(["line"] * 501),
        )
        (skill / "references").mkdir()
        (skill / "references" / "long.md").write_text("\n".join(["line"] * 301) + "\n", encoding="utf-8")
        issues = validate_skills.validate_skill(skill, repo_root=self.root)
        warnings = [issue.message for issue in issues if issue.severity == "warning"]
        self.assertTrue(any("body has" in message and "limit >500 warning" in message for message in warnings))
        self.assertTrue(any("no table of contents" in message for message in warnings))

        (skill / "references" / "long.md").write_text(
            "# Long\n\n## Contents\n\n" + "\n".join(["line"] * 301) + "\n", encoding="utf-8"
        )
        issues = validate_skills.validate_skill(skill, repo_root=self.root)
        warnings = [issue.message for issue in issues if issue.severity == "warning"]
        self.assertFalse(any("no table of contents" in message for message in warnings))

    def test_cli_strict_and_discovery(self):
        write_skill(
            self.root,
            "cli-skill",
            "name: cli-skill\ndescription: CLI test. Use when testing.\n",
            body="\n".join(["line"] * 501),
        )
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = validate_skills.main([str(self.root / "skills"), "--root", str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("1 warning(s)", out.getvalue())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = validate_skills.main([str(self.root / "skills"), "--root", str(self.root), "--strict"])
        self.assertEqual(code, 1)

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = validate_skills.main(["--strict"])
        self.assertEqual(code, 0, out.getvalue())
        self.assertIn("0 error(s)", out.getvalue())


if __name__ == "__main__":
    unittest.main()
