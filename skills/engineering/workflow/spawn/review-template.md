# Review Capsule: <short title>

## Goal

Review this diff on the three review axes. Do not re-implement.

## Diff and checkout

- Review mode: deep (repo checkout) | delta-only | shallow (diff-only)
- Checkout path (required for deep):
- Fixed point:
- Head:
- Diff command: `git diff <fixed-point>...HEAD`
- Commits: `git log <fixed-point>..HEAD --oneline`

## Axes

Run all three axes in fresh contexts; never share findings or rerank across axes.
Omit an axis only when the requester explicitly narrows scope, and record it as not run.

- **Correctness & Blast Radius:** adversarial; in deep mode inspect real repository
  files, trace callers and callees, recover base-branch intent via git history,
  verify end-to-end consumers and YAGNI, and state unverified runtime assumptions.
- **Standards:** documented repo standards paths plus the compact Fowler
  code-smell baseline. Baseline smells apply only to this axis.
- **Spec:** originating issue, RFC, or spec paths or URLs. When none exists, the
  PR body is an author claim to challenge, not an authoritative spec.
- Out of scope (do not demand):

## Constraints

- Read-only unless the requester explicitly asked for fixes.
- Do not merge, rank, or rerank findings across axes.
- Never cite automated bot approvals as correctness evidence.
- Things the reviewer must not do:

## Expected Return

Report header `Mode: <mode>`. Findings only under separate
`## Correctness & Blast Radius`, `## Standards`, and `## Spec` sections, each
with a one-line summary and the axis findings. Under 400 words per axis unless
the requester specifies otherwise. For BB, name the requesting thread and say
how and when to return the findings.

## Recommended Next Action

Run each review axis in a fresh context and return findings.
