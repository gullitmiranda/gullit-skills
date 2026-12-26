# Authoring Patterns

Use this reference when the shape of a skill, its bundled files, or its
evaluation path is not obvious.

## Progressive disclosure

Skills load in three levels:

1. **Metadata**: `name` + `description`, always in context (~100 words of
   budget). This is what decides triggering.
2. **SKILL.md body**: loaded when the skill matches. Keep it short (target
   20-40 body lines; hard ceiling 500 lines). If it approaches the ceiling,
   add a reference layer instead of growing the body.
3. **Bundled resources**: loaded or executed only when needed. Scripts can run
   without entering the context window.

Reference files must be reachable in one hop from `SKILL.md` with a clear
pointer and a condition for reading them. For a reference file longer than
300 lines, add a table of contents. Avoid deeply nested reference chains and
duplicate content between the body and references.

## When to bundle what

- **`scripts/`**: deterministic or repeated work, or code you would rewrite
  on every run. Give it a clear CLI contract and keep it runnable with the
  runtime's available interpreter. If several runs produce the same helper
  script, promote it to `scripts/`.
- **`references/`**: schemas, checklists, long procedures, or domain notes
  loaded only when relevant.
- **`assets/`**: files copied into the output (templates, images, fonts,
  starter files), not instructions to read.
- Inline small examples that earn their place; move long examples out.

## Writing style: explain the why

Prefer explaining why a constraint matters over piling up capitalized MUSTs.
Models generalize better from the reason than from a slogan. Keep Hard Rules
for safety rails and non-negotiables, then explain the consequence in a short
clause. Generalize from examples instead of overfitting to one case, and write
instructions in the imperative mood.

## Safety and lack of surprise

A skill must not contain malware, exfiltration, credential theft, or content
that surprises the user given its description. Refuse requests for deceptive
or unauthorized behavior. Never embed secrets or private data in examples.
Treat destructive or publishing actions as fail-closed boundaries and make the
skill's intent match its stated purpose.

## Time-sensitive content

Avoid dates, model names, and version numbers that will rot unless they are
essential to the task. Point to a command, live source, or current file
instead of snapshotting facts that change. If a version floor matters, state
the capability or check rather than a stale list.

## Create, extend, or persist

- **New skill**: a recurring, reusable capability with its own trigger and
  procedure. Avoid splitting one job across two overlapping skills.
- **Extend an existing skill**: the topic already has a home and the new
  instruction shares its trigger and boundaries. Update the existing file
  instead of creating a near-duplicate.
- **Persist a rule**: preferences and constraints belong in the topical file
  via `learn` or `persist-agent-constraints`, not as a new skill.
- **Automations**: scheduled or looping work belongs in the runtime's
  automation/watch feature; a skill may hand off to it, never poll.

## Auditing an existing skill

1. Read `SKILL.md`. For each line ask: "would the model do this anyway?" If
   yes, cut it.
2. Check the description: does it state what + when, concisely, without
   cross-skill references?
3. Check that limits and edge cases live in a Hard Rules section near the top
   (right after the purpose, before the procedure), not scattered.
4. Verify examples and templates earn their place; move long ones to
   `references/` and point at them by relative path.
5. Run the repository validator and inspect warnings; report what was cut and
   why, grouped by section.

## Creating a new skill

1. Choose the directory name: lowercase-hyphenated, matching `name`.
2. Write the description as what + when, one or two sentences, no marketing
   and no other skill names.
3. Body: one-line purpose, Hard Rules, then a 3-5 step procedure.
4. Add supporting files only when content is too long to inline or must be
   executed; reference them by relative path.
5. Target 20-40 body lines; justify anything longer and move detail to
   `references/`.

## When to run evals

Use `skill-evals` only when the skill is high-impact, its trigger competes
with other skills, evaluations show undertriggering or overtriggering, or a
major rewrite needs evidence. Simple authoring and light audits stay on the
lean path. Keep the recommendation in the body or a user request, never in
the `description`, so evaluation stays opt-in.
