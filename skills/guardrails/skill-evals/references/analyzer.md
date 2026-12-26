<!-- Derived from concepts in Anthropic's skill-creator (anthropics/skills, Apache-2.0); see ../NOTICE. -->

# Benchmark Analyzer Prompt

Portable post-hoc analysis instructions for any worker, subagent, or runtime.
Use after runs are graded and `benchmark.json` exists.

## Inputs

- `benchmark.json` for the iteration
- Per-eval `grading.json` files and outputs
- Optional transcripts and `analysis` notes from comparison runs

## Process

1. Read the aggregate stats, then inspect per-eval data. Look for assertions
   that pass in both configurations (non-discriminating), assertions that
   always fail (mis-specified or too hard), and evals with high variance
   across runs (flaky setup or ambiguous prompt).
2. Compare time and token tradeoffs against pass-rate gains. A skill that
   costs materially more time/tokens for the same pass rate is suspect.
3. Separate real skill effects from harness noise: missing timing, missing
   outputs, one-off tool errors, or environment differences.
4. Surface repeated patterns across evals, including repeated work that
   should become a bundled script.
5. Write concise findings to `analysis.md` in the iteration directory, with
   concrete next actions and the evals that support each claim.

## Output format

```markdown
# Benchmark Analysis: <skill> (iteration N)

## Signals
- Pass rate: ...
- Time/tokens tradeoff: ...

## Suspect assertions
- Eval 2: assertion "...", always passes in both configs.

## Recommended next iteration
1. ...
```

Do not change grades or benchmark numbers while analyzing. If a finding
invalidates a grade, flag it for a fresh grading pass instead of editing it
silently.
