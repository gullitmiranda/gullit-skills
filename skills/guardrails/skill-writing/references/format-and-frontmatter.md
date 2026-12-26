# Format and Frontmatter

Portable rules for the Agent Skills layout, independent of any editor's
built-in authoring helper.

## Frontmatter

Every skill is a directory with `SKILL.md` at its root. Frontmatter is YAML
between the opening `---` on line 1 and the closing `---`.

Required keys:

- `name`: kebab-case (`^[a-z0-9]+(?:-[a-z0-9]+)*$`), at most 64 characters, and
  identical to the parent directory name.
- `description`: 1-1024 characters, no `<` or `>`. State what the skill does
  and when to use it; keep it one or two sentences. Never reference other
  skills here.

Allowed optional keys:

- `license`: license identifier or short reference.
- `allowed-tools`: tool allowlist understood by runtimes that support it.
- `metadata`: runtime-specific extension data.
- `compatibility`: required tools, dependencies, or environment notes, at most
  500 characters.
- `disable-model-invocation`: boolean used by Action-class skills (see the
  main skill). Some runtimes ignore it; keep the description self-guarding.

Do not invent extra keys. A stray marker such as `TODO:` belongs in the body,
not in frontmatter. Prefer block scalars (`>-` or `|`) for long descriptions
instead of one unreadable line.

Minimal example:

```markdown
---
name: example-skill
description: >-
  Summarize a repository change for review. Use when the user asks for a
  compact review summary or a release-note draft.
---

# Example Skill
```

## Anatomy

```text
skill-name/
  SKILL.md        # required: frontmatter + instructions
  references/     # optional: docs loaded on demand
  scripts/        # optional: deterministic helpers
  assets/         # optional: templates or files copied into output
```

Reference bundled files by relative path from `SKILL.md` (for example
`references/checklist.md` or `scripts/check.py`). Do not use absolute machine
paths or private repository URLs.

## Multi-runtime discovery and distribution

- The Agent Skills layout is portable across runtimes that scan a skills
  directory for `<name>/SKILL.md`; `SKILL.md` is the single source of truth.
- The `ai-skills` CLI installs into agent-specific locations: the shared
  cross-agent directory (`~/.agents/skills/`) is native for Pi-style agents,
  with links or copies for Claude Code, Codex, and Cursor. Cursor uses
  materialized copies instead of symlinks, so edits to the source repository
  need `ai-skills update` to refresh the copy.
- A repository may expose skills under `.agents/skills/`, `skills/`, or
  `.<agent>/skills/`; discovery collects every directory containing a
  `SKILL.md` and deduplicates by skill directory name.
- Edit the source clone of a skill repository, never the installed symlink or
  the CLI cache. Commit in the source, then refresh installed copies with
  `ai-skills update`.
- Different runtimes honor different optional frontmatter keys. Keep the
  behavior safe when a key is ignored, and do not depend on a runtime-specific
  authoring command for format rules.

## Validation

From the repository root, run `python3 scripts/validate_skills.py` (or pass
skill directories or `SKILL.md` paths). It checks required frontmatter, the
key allowlist, name/description limits, relative local references, and emits
warnings for oversized bodies or reference files without a table of contents.
