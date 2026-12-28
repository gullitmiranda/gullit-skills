---
name: spawn
description: Launch a new agent with the right context - fork for full context, a distilled context capsule for a fresh child thread, or nothing at all when the same thread can simply continue later. Use when the user runs /spawn or asks for a subagent, handoff, fork, or a capsule for cross-tool transfer.
---

# Spawn

Seed new agents with the right context and route their results to the thread that needs them.

## Hard Rules

- Spawn or message other BB threads only when the user explicitly asks for
  that coordination. You can reply to a thread that messaged you without a
  separate request.
- Inside BB (`$BB_THREAD_ID`), use `bb thread fork` for full context and
  `bb thread spawn --project <project-id> --prompt-file -` for a fresh thread.
  Pass `--environment "$BB_ENVIRONMENT_ID"` when the new thread needs the
  exact same checkout. Outside BB, print a manual handoff capsule.
- A fork needs no capsule: the point of forking is the full context. A capsule is for a fresh agent.
- Do not include secrets or private credentials.
- Do not include work-only information in personal or public repositories unless it is explicitly safe.
- Every claim was true when written. Mark validation as stale unless it was run in the current session or is immutable CI evidence; treat branches, PRs, and issues as possibly moved on.
- Do not hide blockers; make them explicit.
- Do not duplicate content already captured in durable artifacts (specs, plans, ADRs, issues, commits, diffs); reference them by path or URL.
- **Always a snippet in chat:** whenever the capsule appears in the conversation, print its complete content as one fenced `markdown` block, with recommendations and other reader-facing guidance outside it. For native delivery, the spawn prompt is the capsule; show it in chat only if the user asks to preview it.
- **Language:** write the capsule in the language of the conversation that requested it, not the English artifact default in `user-preferences`. Template section headings follow that language too. Language of the capsule does not change the language of durable returns.
- **Review capsules** (Correctness & Blast Radius, Standards, Spec, security, or block review): include only the review mode, diff command, commit list, checkout path when deep, spec/plan paths, and standards paths (plus expected return). Do **not** include the implementer's debug narrative, failed-command archaeology, or chat history. Prefer [review-template.md](review-template.md) over the full template.

## Process

1. Pick the destination. Reuse the owning thread for follow-ups; do not spawn
   a new thread just to relay a message.
   - **Same thread, later:** no artifact — thread persistence is the handoff. Say so and stop; suggest `bb thread compact` when the context is bloated instead of writing a capsule.
   - **Fork:** continue with full context → `bb thread fork`. No capsule.
   - **Short-lived worker or ongoing workstream:** fresh, focused context → capsule as the spawn prompt. In BB, choose the role and return route below.
   - **Cross-tool agent, future resume, or a dead surface:** capsule in chat for the user to carry.
2. For a fresh thread or manual handoff, write the smallest capsule that preserves the next action, durable decisions, and constraints. Choose an implementation or review capsule.
3. Prefer links, paths, branch names, issue numbers, and validation commands over raw transcript excerpts. Use [review-template.md](review-template.md) for reviews; otherwise [template.md](template.md).
4. End with one recommended next action. For fresh BB threads, name the recipient, what they need back, and when to send it in the initial prompt. Deliver natively without echoing the capsule.

## BB return routes

- **Ongoing workstream:** use `--visibility visible`. If it belongs under a
  coordinator, set `--parent-thread <coordinator-id>` (`--parent-self` when
  the caller is the coordinator) and `--parent-notifications stuck`. This
  suppresses completion reports, not failures, interruptions, or blocking
  questions and approvals. The user answers local questions in the owning
  thread; the coordinator does not relay them. If the workstream must outlive
  the coordinator, link an independent thread instead: archiving a parent
  archives its children.
- **Short-lived worker:** parent it to the requester. Use
  `--parent-notifications auto` when the requester needs the final response
  from that turn. Return it once, in the final response, not also via `tell`.
- **Direct coordination:** send a dependency or result to the thread that needs
  it; do not relay through the parent. With `stuck` or `off`, use `bb thread tell`
  for results the parent requested; `off` also silences automatic blockers and
  failures. Escalate only when the coordinator needs to resolve a conflict or
  change a shared priority, contract, or milestone. Keep the detailed report
  in its own thread. Send only what changed, the action needed, and a link.
  Use `bb thread tell <thread-id> --mode queue` for routine messages. Do not
  send acknowledgements.
