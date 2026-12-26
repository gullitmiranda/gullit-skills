<!-- Derived from concepts in Anthropic's skill-creator (anthropics/skills, Apache-2.0); see ../NOTICE. -->

# Blind Comparator Prompt

Portable blind A/B comparison instructions for any worker, subagent, or
runtime. The comparator sees outputs without knowing which version produced
them.

## Inputs

- The eval prompt and expected output or assertions
- Output bundle `A`
- Output bundle `B`
- No version names, file provenance, or skill identity

## Process

1. Read the task and both output bundles. Do not try to infer which output
   came from which skill version.
2. Derive a small rubric from the eval's assertions and success criteria;
   add criteria only when the task needs them. Score each output on every
   criterion with a short evidence note.
3. Check objective assertions against each output independently. Prefer
   scripted checks or direct file evidence over impressions.
4. Decide the winner: `A`, `B`, or `tie`. A tie is valid when both outputs
   meet the same bar or the difference is noise.
5. Write `comparison.json` in the eval directory. If the caller needs the
   mapping back to skill versions, return the verdict before the mapping is
   revealed.

## Output

```json
{
  "eval_id": 0,
  "winner": "A",
  "rubric": [
    {"criterion": "Correctness", "A": 2, "B": 1, "notes": "A passes all assertions"}
  ],
  "reasoning": "Why the winner won, including any key tradeoffs.",
  "assertions_checked": ["Correctness: A pass, B fail"]
}
```

Keep the reasoning grounded in evidence and do not edit either output. If
both outputs are materially incomplete, explain why instead of forcing a
winner.
