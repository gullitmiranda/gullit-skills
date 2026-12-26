# Skill Writing and Skill Evals Renewal

Status: implemented locally; publication pending owner approval.

## Context

The owner approved Option A from the investigation of Anthropic's
`skill-creator` versus this repository's authoring skills: renew
`skill-writing` with portable authoring guidance and add an optional
`skill-evals` sibling for empirical evaluation and trigger tuning, without
coupling the core contract to one runtime.

Reference inspected: `anthropics/skills`, `skills/skill-creator`, commit
`719bc4d770751e89b8937629f83a2f87bcdef070` (2026-12-22), Apache-2.0.

## Decisions

- `skill-writing` stays the default lean authoring and audit path. Its body is
  40 lines (down from 62); detailed rules moved to
  `references/format-and-frontmatter.md` and
  `references/authoring-patterns.md`.
- Portable format rules replace the exclusive dependence on Zed's built-in
  `create-skill`: name/description limits, allowlist (including
  `disable-model-invocation` and `metadata`), anatomy, and multi-runtime
  discovery/distribution notes.
- Authoring guidance adopts progressive disclosure, script/reference/asset
  choices, explaining the why, safety/lack of surprise, avoiding
  time-sensitive content, and create-vs-extend-vs-persist routing, while
  preserving the lean standard, Hard Rules placement, description trigger
  rules, invocation classes, and audit/create checklists.
- `skill-evals` is placed under `skills/guardrails/skill-evals/` and uses
  Action-class invocation (`disable-model-invocation: true`, description
  phrased for `/skill-evals` or an explicit user request). It is a heavy,
  opt-in workflow that creates workspace artifacts, runs multiple executions,
  and can edit a skill after review; this matches the existing Action skills
  (`pr-babysit`, `pr-delivery`, `end`). Runtimes that ignore the flag still
  get a description guard.
- Trigger evaluation is adapter-based. `--adapter dry-run` validates queries,
  splits 60/40 stratified train/test, and writes a portable JSON/Markdown
  plan; `--adapter claude` runs `claude -p` stream-json detection inside the
  adapter. The central runner has no `.claude/commands` dependency.
- The review viewer is static and offline: no external fonts, CDNs, or
  network scripts.
- Upstream Claude.ai/Cowork instructions, `.skill` packaging, the generic
  "pushy" description advice, and CDN-dependent viewer assets are explicitly
  excluded.
- Adaptation from upstream is attributed in `NOTICE`, `UPSTREAM-LICENSE.md`,
  and file headers. The repository keeps the no-blind-vendoring rule in
  `docs/references.md`.
- Repository validation is automated with stdlib-only
  `scripts/validate_skills.py` (frontmatter, allowlist, relative references,
  warnings for oversized bodies/references) plus unit tests and a GitHub
  Actions workflow.
- Two trivial existing frontmatter issues found by the validator were fixed:
  stray `TODO:` frontmatter in `zed-threads` and `<workspace>` placeholders
  in the `agent-notes` description. `quality` also got an explicit relative
  path to the sibling `gremlin-clean` script.

## Metrics

| Item | Before | After |
| --- | --- | --- |
| `skill-writing` SKILL.md total lines | 66 | 44 |
| `skill-writing` body lines | 62 | 40 |
| `skill-writing` reference files | 0 | 2 (184 lines) |
| `skill-evals` scripts | 0 | 4 (1,470 lines) |
| Repository validator/tests | none | validator + 31 tests |

## Follow-ups

- Review the local branch and approve publication before any push or PR.
- Run real Claude Code trigger evals on a high-impact skill when available;
  the self-test used dry-run plans and mock grading/timing.
- Add additional runtime adapters (Orca workers/Pi, Codex/Zed manual) through
  the adapter contract as real usage justifies them.
