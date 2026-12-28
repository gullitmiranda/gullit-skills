# gullit-skills

Personal skills for AI coding agents, following the [Agent Skills](https://agentskills.io) open standard.

## Repository layout

```text
skills/                        # Cross-agent skills by primary responsibility
  engineering/
  workspace/
  guardrails/
  integrations/
  reporting/
  personal/

docs/                          # Workflow composition and runtime adapters
  skills-map.md
  workflows/
  tool-adapters/

scripts/                       # Repository validation tooling
  validate_skills.py

tests/                         # Python unittest suite

.agents/                       # This repository's agent workspace contract
  AGENTS.md
  notes/                       # Tracked durable working knowledge
  plans/                       # Local ignored implementation plans
```

Skills are organized in nested source homes by primary responsibility. Reinstall skills from this tree before continuing the CLI rewrite.

## Agent workspace

`.agents/AGENTS.md` is the authority for agent working artifacts in this repository:

- `.agents/plans` and `.cursor/plans` are the same ignored local plan tree (one real directory, one symlink, either direction).
- In Cursor, plans are written through `.cursor/plans` so Cursor plan formatting applies.
- `.agents/notes/` holds tracked durable working knowledge.
- `.agents/scratch/` holds ignored disposable material.
- Do not create a second real plan directory. If the other path is missing, add the relative symlink without asking which side is canonical.

## Workflow entry points

The core workflow is self-contained and composes small skills instead of requiring third-party installs:

- `work-intake`: inspect context and select the smallest next route.
- `work-plan`: create or refine one ready local implementation plan.
- `build-plan`: execute one ready local implementation plan.
- `code-review`: review a fixed change on three independent axes: Correctness & Blast Radius, Standards, and Spec.
- `incremental-delivery`: coordinate multiple independent deliveries.
- `work-closeout`: assess a plan or work context and perform confirmed closeout actions.
- `end`: end the session with hygiene, plan archival, and worktree teardown.
- `agent-workspace`: establish or migrate the workspace contract.
- `agent-notes`: manage tracked notes and their lifecycle.
- `cursor-project-path-migration`: move a Cursor project path with reversible workspace-state recovery.
- `cursor-zed-handoff`: resume a Cursor conversation in Zed without losing the option to return.


See [`docs/skills-map.md`](docs/skills-map.md) for the workflow map, [`docs/workflows/`](docs/workflows/) for examples, and [`docs/tool-adapters/`](docs/tool-adapters/) for runtime guidance.

## Skill authoring and maintenance

- `skill-writing`: author or audit lean skills with portable format and authoring-pattern references.
- `skill-evals`: optional eval, benchmark, and trigger-tuning workflow with runtime adapters and an offline review packet.

Validate the repository locally:

```bash
python3 scripts/validate_skills.py --strict
python3 -m unittest discover -s tests -v
```

## SKILL.md format

Each skill is a `SKILL.md` file with YAML frontmatter:

```markdown
---
name: my-skill
description: Short description of what the skill does and when to use it.
---

# My Skill

Instructions for the agent.
```

See the [Agent Skills specification](https://agentskills.io) for the full format reference and `skill-writing`'s format reference for the portable key allowlist and validation rules.

## Install

Requires [ai-skills-cli](https://github.com/gullitmiranda/ai-skills-cli).

```bash
# Install all cross-agent skills
ai-skills add gullitmiranda/gullit-skills

# Install one workflow entry point
ai-skills add https://github.com/gullitmiranda/gullit-skills/tree/main/skills/engineering/discovery/work-intake

# Install the agent workspace contract
ai-skills add https://github.com/gullitmiranda/gullit-skills/tree/main/skills/workspace/agent-workspace

# Pin to a specific ref
ai-skills add gullitmiranda/gullit-skills --ref v1.0.0
```

<details>
<summary>Don't have <code>ai-skills</code> yet?</summary>

```bash
curl -fsSL https://raw.githubusercontent.com/gullitmiranda/ai-skills-cli/main/scripts/install | bash
```

Or review the script before running:

```bash
curl -fsSL https://raw.githubusercontent.com/gullitmiranda/ai-skills-cli/main/scripts/install -o /tmp/ai-skills-install.sh && \
  less /tmp/ai-skills-install.sh && \
  read -p "Execute? [y/N] " -n 1 -r && echo && \
  [[ $REPLY =~ ^[Yy]$ ]] && bash /tmp/ai-skills-install.sh
```

</details>
