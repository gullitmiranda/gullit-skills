---
name: spawn
description: Launch a new agent with the right context - fork for full context, or the smallest useful context capsule seeded into a fresh thread. Use when the user runs /spawn or asks for a subagent, handoff, fork, or a capsule for later resume or cross-tool transfer.
---

# Spawn

Launch a new agent seeded with the right context: fork to continue with full context, or a fresh thread with a distilled capsule.

## Hard Rules

- Inside BB (`$BB_THREAD_ID`), deliver natively: `bb thread fork` for full context, `bb thread spawn --prompt-file -` with the capsule for a fresh thread, passing `--environment "$BB_ENVIRONMENT_ID"` when the new thread must see the same files. Outside BB, print the capsule in chat and let the user carry it.
- A fork needs no capsule: the point of forking is the full context. A capsule is for fresh agents.
- Do not include secrets or private credentials.
- Do not include work-only information in personal or public repositories unless it is explicitly safe.
- Every claim was true when written. Mark validation as stale unless it was run in the current session or is immutable CI evidence; treat branches, PRs, and issues as possibly moved on.
- Do not hide blockers; make them explicit.
- Do not duplicate content already captured in durable artifacts (specs, plans, ADRs, issues, commits, diffs); reference them by path or URL.
- **Always a snippet in chat:** whenever the capsule appears in the conversation, print its complete content as one fenced `markdown` block, with recommendations and other reader-facing guidance outside it. Native delivery is the exception: the spawn prompt is the capsule; do not print a second copy.
- **Language:** write the capsule in the language of the conversation that requested it, not the English artifact default in `user-preferences`. Template section headings follow that language too. Language of the capsule does not change the language of durable returns.
- **Review capsules** (Standards, Spec, Bugbot, security, or block review): include only the diff command, commit list, spec/plan paths, and standards paths (plus expected return). Do **not** include the implementer's debug narrative, failed-command archaeology, or chat history. Prefer [review-template.md](review-template.md) over the full template.

## Process

1. Choose the continuation: full context → fork; fresh and focused → capsule. If the user described what the next session will focus on, tailor the capsule to it.
2. Identify the target audience (child subagent, parallel workstream, future resume, cross-tool agent) and capsule type (implement vs review).
3. Write the capsule with only the context needed for the next action; preserve durable decisions and constraints without over-preserving stale implementation details. Prefer links, paths, branch names, issue numbers, and validation commands over raw transcript excerpts. Use [review-template.md](review-template.md) for reviews; otherwise [template.md](template.md).
4. End with one recommended next action. For child agents, state the expected return format.
5. Deliver per the BB rule above; outside BB, the fenced capsule in chat is the deliverable.
