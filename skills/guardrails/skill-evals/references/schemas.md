<!-- Derived from concepts in Anthropic's skill-creator (anthropics/skills, Apache-2.0); see ../NOTICE. -->

# Eval Schemas

Compact JSON contracts shared by the scripts and the review viewer. Keep
fields exact: the aggregator and viewer depend on these names.

## evals.json

Placed at `evals/evals.json` next to the skill or passed explicitly.

```json
{
  "skill_name": "example-skill",
  "evals": [
    {
      "id": 0,
      "name": "create-valid-skill",
      "prompt": "Create a skill for ...",
      "expected_output": "A valid SKILL.md with ...",
      "files": [],
      "assertions": [
        "SKILL.md has valid frontmatter",
        "Body is at most 40 lines"
      ]
    }
  ]
}
```

`id` is a unique integer; `name` is an optional descriptive slug (defaults to
`eval-<id>`). `files` lists optional input paths. `assertions` may start empty
and be filled while runs execute.

## eval_metadata.json

Written by `init_eval_workspace.py` inside each `eval-<id>/` directory:

```json
{
  "eval_id": 0,
  "eval_name": "create-valid-skill",
  "prompt": "Create a skill for ...",
  "expected_output": "A valid SKILL.md with ...",
  "files": [],
  "assertions": ["SKILL.md has valid frontmatter"]
}
```

## grading.json

Written per run at `eval-<id>/<configuration>/grading.json`, where
`<configuration>` is `with_skill` or `baseline`.

```json
{
  "eval_id": 0,
  "eval_name": "create-valid-skill",
  "configuration": "with_skill",
  "expectations": [
    {
      "text": "SKILL.md has valid frontmatter",
      "passed": true,
      "evidence": "name and description present; validator exited 0"
    }
  ],
  "notes": "Optional observations"
}
```

The expectation fields `text`, `passed`, and `evidence` are required.
Pass rate for a run is `passed / len(expectations)`.

## timing.json

Written per run next to `grading.json`:

```json
{
  "total_tokens": 12000,
  "duration_ms": 18500,
  "total_duration_seconds": 18.5
}
```

`total_tokens` and either `duration_ms` or `total_duration_seconds` are used
for benchmark aggregates; missing timing is reported as a warning.

## benchmark.json

Written by `aggregate_benchmark.py` at `iteration-<N>/benchmark.json`:

```json
{
  "skill_name": "example-skill",
  "iteration": 1,
  "generated_at": "2026-01-01T00:00:00Z",
  "configurations": {
    "with_skill": {
      "pass_rate": {"mean": 0.75, "stddev": 0.25, "min": 0.5, "max": 1.0, "count": 2},
      "time_seconds": {"mean": 18.5, "stddev": 0.0, "min": 18.5, "max": 18.5, "count": 2},
      "tokens": {"mean": 12000.0, "stddev": 0.0, "min": 12000.0, "max": 12000.0, "count": 2}
    },
    "baseline": {}
  },
  "delta": {"pass_rate": 0.25, "time_seconds": 2.0, "tokens": 1500.0},
  "evals": [
    {
      "eval_id": 0,
      "eval_name": "create-valid-skill",
      "with_skill": {"pass_rate": 1.0, "time_seconds": 18.5, "tokens": 12000.0, "runs": 1},
      "baseline": {"pass_rate": 0.5, "time_seconds": 16.5, "tokens": 10500.0, "runs": 1},
      "delta": {"pass_rate": 0.5, "time_seconds": 2.0, "tokens": 1500.0}
    }
  ],
  "warnings": []
}
```

`delta` is `with_skill - baseline`; it is `null` when either configuration is
missing. `stddev` is the sample standard deviation (`n - 1`) and all numbers
are rounded to four decimals.

## comparison.json

Written by a blind comparator for one eval:

```json
{
  "eval_id": 0,
  "winner": "A",
  "rubric": [
    {"criterion": "Correctness", "A": 2, "B": 1, "notes": "A meets all assertions"}
  ],
  "reasoning": "A satisfies the objective checks with clearer evidence.",
  "assertions_checked": ["A: pass", "B: fail"]
}
```

`winner` is `"A"`, `"B"`, or `"tie"`. Labels A and B are randomized before
review; reveal the mapping after recording the verdict.

## trigger_queries.json

Input to `run_trigger_eval.py` (a bare array of query objects is also accepted):

```json
{
  "skill_name": "example-skill",
  "queries": [
    {"id": 1, "query": "Create a skill for ...", "should_trigger": true, "category": "explicit"},
    {"id": 2, "query": "What time is it?", "should_trigger": false, "category": "unrelated"}
  ]
}
```

Use 12-20 realistic queries with near-miss negatives. The dry-run adapter
splits 60/40 stratified by `should_trigger`, runs each query 3 times by
default, and passes a query when the trigger rate meets the threshold for its
expected label.

## feedback.json

Exported from the offline review HTML:

```json
{
  "status": "complete",
  "reviews": [
    {
      "eval_id": 0,
      "eval_name": "create-valid-skill",
      "run_id": "eval-0",
      "feedback": "The output looks correct.",
      "timestamp": "2026-01-01T00:00:00Z"
    }
  ]
}
```
