# Runtime Adapters

The eval contract is runtime-agnostic. An adapter only translates the same
request into a runtime's execution mechanism and returns normalized results.

## Shared contract

For behavior evals, each run receives:

- the eval prompt, expected output, and assertion list;
- the skill path for the `with_skill` run, or a snapshot/none for `baseline`;
- an isolated working directory (never the live user repository);
- an output directory to save artifacts and a place to record `timing.json`
  (`total_tokens`, `duration_ms` or `total_duration_seconds`).

For trigger evals, the contract is:

- skill name and current `description` read from `SKILL.md`;
- a query, `should_trigger` label, and a `run` index;
- a boolean "was the skill consulted?" result per run.

Adapters must not leak private data, must not write into tracked skill files
during a run, and must report missing CLIs, authentication, or timeouts with a
clear error instead of silently treating them as a pass.

## Claude Code

- Trigger eval uses the built-in `claude` adapter:
  `python3 scripts/run_trigger_eval.py --adapter claude --skill-path <dir>
  --queries <file> --workspace <dir>`.
- It requires the `claude` CLI on `PATH` and an authenticated Claude Code
  session. It invokes `claude -p <query> --output-format stream-json
  --verbose --include-partial-messages` and detects a `Skill` or `Read` tool
  call that references the temporary skill marker.
- The adapter creates a throwaway project directory with a temporary
  `.claude/commands/<marker>.md` entry and removes it after each query. This
  detail is encapsulated in the adapter; the central runner and other
  adapters do not depend on `.claude/commands`.
- For behavior evals, run each prompt in a fresh workspace with the skill
  available, save outputs, and capture timing from the CLI or worker event
  metadata. Grade afterward with the portable grader prompt.

## Orca workers and Pi

- Use the dry-run plan as the source of truth:
  `python3 scripts/run_trigger_eval.py --adapter dry-run --skill-path <dir>
  --queries <file> --workspace <dir>` writes `trigger_plan.json` and
  `trigger_plan.md` with the stratified train/test split and per-query
  instructions.
- Run `with_skill` and `baseline` in parallel in separate worktrees or
  disposable workspaces. Give each worker only the task prompt, the skill
  path (or snapshot), and the output directory. Do not reveal expected
  `should_trigger` labels when running trigger queries.
- Collect each worker's outputs, trigger verdict, token/duration metadata, and
  write the normalized `grading.json` and `timing.json` files before running
  `aggregate_benchmark.py`.
- Isolated workers are preferred because they prevent skill loading from
  leaking across runs. Keep worker artifacts in an untracked workspace.

## Codex, Zed, and manual runs

- Use `trigger_plan.md` as a checklist, or run the plan manually or with the
  runtime's native subagents in isolated filesystem directories.
- Record one JSON object per query/run (`query_id`, `run`, `triggered`) and
  feed it into a small aggregator script if needed; for behavior evals save
  `outputs/`, `grading.json`, and `timing.json` in the expected layout.
- The static viewer works without any runtime network access or browser
  server; open `review.html` locally and export `feedback.json`.

## Adding an adapter

`run_trigger_eval.py` keeps adapters in one registry. To add a runtime:

1. Implement a callable or class with a stable `name` that accepts the
   shared request and returns normalized query results with `query`,
   `should_trigger`, `trigger_rate`, `triggers`, `runs`, and `pass`.
2. Register it in `ADAPTERS` in `scripts/run_trigger_eval.py`.
3. Keep runtime-specific flags, temp files, and stream parsing inside the
   adapter; do not add runtime branches to the central workflow.
4. Add a unit test with a mocked stream/process so CI does not need the real
   CLI or credentials.
