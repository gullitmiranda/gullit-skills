---
name: skill-evals
description: Evaluate, benchmark, and tune the triggering of an agent skill with portable evals and an offline review packet. Use when the user runs /skill-evals or explicitly asks to evaluate, benchmark, compare, or optimize a skill's triggering.
disable-model-invocation: true
---

# Skill Evals

Opt-in evaluation workflow for skills: compare with-skill vs. baseline
behavior, aggregate benchmarks, and tune triggering without coupling the
contract to one runtime.

## Hard Rules

- **Explicit request only.** Run only when the user invokes `/skill-evals` or
  explicitly asks to evaluate, benchmark, compare, or optimize a skill.
- **Isolate runs.** Execute each run in its own workspace; never point an
  adapter at a live user repository or mutate the skill under evaluation
  mid-run. Snapshot the old version before comparing.
- **Offline review.** Generated HTML must not load CDNs, remote fonts, or
  network scripts; use the local static viewer.
- **No secrets or private data.** Keep prompts, outputs, and feedback generic;
  never embed credentials or private identifiers.
- **Record evidence.** Every run needs `grading.json` and `timing.json`; a
  benchmark without evidence is not a result.

## Workflow

1. **Define evals.** Write `evals/evals.json` beside the skill (or pass a
   path) with realistic prompts and objective assertions; use human review for
   subjective style. Shapes: [schemas](references/schemas.md).
2. **Prepare workspace.** Run `scripts/init_eval_workspace.py --skill-path
   <dir> --evals <file> --workspace <dir> [--iteration N]`; it creates
   `iteration-N/eval-<id>/{with_skill,baseline}/outputs/` plus metadata.
3. **Execute via adapter.** Follow
   [runtime adapters](references/runtime-adapters.md): run with-skill and
   baseline in isolated workspaces, save outputs and timing tokens/duration.
   Keep run artifacts untracked.
4. **Grade and aggregate.** Follow [grader](references/grader.md) to write
   `grading.json` per run, then run `scripts/aggregate_benchmark.py
   <iteration-dir> [--skill-name <name>]`. Use [comparator](references/comparator.md)
   for blind A/B and [analyzer](references/analyzer.md) for patterns behind stats.
5. **Review offline.** Run `scripts/generate_review.py <iteration-dir>
   [--previous-workspace <dir>]` and open `review.html`; collect
   `feedback.json` and act on repeated issues, not one-off quirks.
6. **Tune triggering.** For description problems, write 12-20 realistic
   should-trigger/should-not-trigger queries in `trigger_queries.json`, then
   run `scripts/run_trigger_eval.py --skill-path <dir> --queries <file>
   --workspace <dir> --adapter dry-run` (or `claude`). Apply a candidate
   description only after held-out evaluation and user review.
