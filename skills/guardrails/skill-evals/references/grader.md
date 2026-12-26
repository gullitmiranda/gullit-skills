<!-- Derived from concepts in Anthropic's skill-creator (anthropics/skills, Apache-2.0); see ../NOTICE. -->

# Grader Prompt

Portable grading instructions for any worker, subagent, or runtime. Grading
is a separate pass from execution: do not rewrite outputs or the skill here.

## Inputs

- `eval_metadata.json` for the eval (prompt, expected output, assertions)
- The run's outputs and, when available, transcript or command log
- `timing.json` and optional execution metrics

## Process

1. Read the eval metadata and the prompt. Restate the assertions in your own
   words so ambiguous wording surfaces before grading.
2. Inspect every output file and relevant transcript step. For each
   assertion, decide `passed: true` or `false`. Do not infer success from the
   agent's own summary; verify the artifact or command result.
3. Record concise evidence: the file path and exact text, command and exit
   code, or measured value that proves the verdict. If an assertion is
   subjective, say so and pass only when a reasonable reviewer would agree.
4. Check whether each assertion actually discriminates: if it would pass
   with or without the skill, flag it in `notes` rather than silently keeping
   it.
5. If an assertion can be checked by a script, prefer running the script and
   cite its result. Do not invent missing evidence.

## Output

Write `grading.json` in the run directory (`with_skill/` or `baseline/`):

```json
{
  "eval_id": 0,
  "eval_name": "descriptive-name",
  "configuration": "with_skill",
  "expectations": [
    {"text": "Assertion text", "passed": true, "evidence": "Path and exact evidence"}
  ],
  "notes": "Non-discriminating assertions or ambiguity observed"
}
```

Use the exact fields `text`, `passed`, and `evidence`; the viewer and
aggregator depend on them. Mark `passed` only when evidence supports it.
Return a short summary plus the path to `grading.json` to the caller.
