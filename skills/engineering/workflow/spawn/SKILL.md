---
name: spawn
description: Launch a new agent with the right context - fork for full context, a distilled context capsule for a fresh child thread, or nothing at all when the same thread can simply continue later. Use when the user runs /spawn or asks for a subagent, handoff, fork, or a capsule for cross-tool transfer.
---

# Spawn

Launch a new agent seeded with the right context. The destination decides the delivery; only a cross-tool transfer needs a capsule the user carries by hand.

## Hard Rules

- Inside BB (`$BB_THREAD_ID`), deliver natively: `bb thread fork` for full context, `bb thread spawn --prompt-file -` with the capsule for a fresh child, passing `--environment "$BB_ENVIRONMENT_ID"` when the child must see the same files. Outside BB, print the capsule in chat and let the user carry it.
- A fork needs no capsule: the point of forking is the full context. A capsule is for a fresh agent.
- Do not include secrets or private credentials.
- Do not include work-only information in personal or public repositories unless it is explicitly safe.
- Every claim was true when written. Mark validation as stale unless it was run in the current session or is immutable CI evidence; treat branches, PRs, and issues as possibly moved on.
- Do not hide blockers; make them explicit.
- Do not duplicate content already captured in durable artifacts (specs, plans, ADRs, issues, commits, diffs); reference them by path or URL.
- **Always a snippet in chat:** whenever the capsule appears in the conversation, print its complete content as one fenced `markdown` block, with recommendations and other reader-facing guidance outside it. Native delivery is the exception: the spawn prompt is the capsule; do not print a second copy.
- **Language:** write the capsule in the language of the conversation that requested it, not the English artifact default in `user-preferences`. Template section headings follow that language too. Language of the capsule does not change the language of durable returns.
- **Review capsules** (Standards, Spec, Bugbot, security, or block review): include only the diff command, commit list, spec/plan paths, and standards paths (plus expected return). Do **not** include the implementer's debug narrative, failed-command archaeology, or chat history. Prefer [review-template.md](review-template.md) over the full template.

## Process

1. Pick the destination:
   - **Same thread, later:** no artifact — thread persistence is the handoff. Say so and stop; suggest `bb thread compact` when the context is bloated instead of writing a capsule.
   - **Fork:** continue with full context → `bb thread fork`. No capsule.
   - **Child subagent or parallel workstream:** fresh, focused context → capsule as the spawn prompt. If the user described the next focus, tailor the capsule to it.
   - **Cross-tool agent, future resume, or a dead surface:** capsule in chat for the user to carry.
2. Write the capsule (child and cross-tool only): the smallest context needed for the next action, durable decisions and constraints without stale implementation detail. Identify the audience (child subagent, parallel workstream, cross-tool agent) and capsule type (implement vs review).
3. Prefer links, paths, branch names, issue numbers, and validation commands over raw transcript excerpts. Use [review-template.md](review-template.md) for reviews; otherwise [template.md](template.md).
4. End with one recommended next action. For children, state the expected return format — the child's final response is reported to the parent automatically.
5. Deliver per the BB rule above; outside BB, the fenced capsule in chat is the deliverable.
