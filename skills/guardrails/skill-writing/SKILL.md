---
name: skill-writing
description: Write or audit agent skills following the lean-skill standard. Use when creating a new skill, reviewing an existing SKILL.md, or when a skill feels verbose, bloated, or ignored by the agent.
---

# Skill Writing

Skills are instructions loaded into a crowded context. Write what the model
would NOT do on its own; cut the rest.

## Hard Rules

- **Description is the trigger.** What it does + when to use; concise, no
  marketing, never reference other skills. Cross-references go in the body.
- **Hard Rules near the top**, after the one-line purpose, before procedure.
- **Short body, explicit boundaries.** Target 20-40 body lines; ceiling 500.
  Detail goes to `references/`.
- **No restating the obvious.** Cut what a competent agent does unprompted.
- **Evaluation stays opt-in.** Mention `skill-evals` only in the body or on a
  user request, never in `description`.

## Invocation Classes

- **Policy/craft** (default): model-invocable; description is the trigger
  ("Use when..."); loading whenever it matches must be safe.
- **Action** (user-invoked): session-level state changes. Set
  `disable-model-invocation: true`; description says "Use when the user runs
  /x or asks to ...". Runtimes may ignore the flag; description is the guard.
- **Automations**: scheduled/looping work is not a skill; route it to the
  runtime's automation/watch feature. A skill hands off, never polls.

## Procedure

1. **Frame**: pick the class, then new skill vs. extend existing vs. rule via
   `learn`/`persist-agent-constraints`; see
   [authoring patterns](references/authoring-patterns.md).
2. **Write/audit**: purpose, Hard Rules, 3-5 step procedure, what+when
   description; portable format in
   [frontmatter](references/format-and-frontmatter.md).
3. **Cut/check**: drop obvious lines; limits near top, detail in references,
   no cross-skill refs in description; run the repository validator from the
   repo root when available.
4. **Report**: what changed/cut and why; flag trigger ambiguity and suggest
   `skill-evals` only when impact is high or triggering is in doubt.
