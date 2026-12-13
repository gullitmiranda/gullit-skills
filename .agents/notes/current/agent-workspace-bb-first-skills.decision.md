# BB-First Skills Revision

Status: structurally complete; validation in real use pending.

## Decisions

- Skills are BB-first. Runtime differences are one-line preconditions ("requires
  running inside BB; outside BB, skip the step"), never per-runtime fallback
  branches. Skills declare what they need, not what other runtimes do.
- `handoff` (upstream) and `context-capsule` merged into `spawn`, organized by
  destination: same-thread-later needs no artifact (thread persistence is the
  handoff; suggest compact when bloated), fork carries full context, a child gets
  the capsule as its spawn prompt, cross-tool gets a fenced capsule in chat.
- `end` archives the BB thread (`bb thread archive --self`) as its final action,
  only on a `closed`/`closed-kept` result; blocked sessions stay unarchived.
  Archive carries children and hidden forks, so closeout must leave no live
  child behind.
- `pr-babysit` delegates watching to the PR Continue plugin (`bb pr-watch`):
  triage what is actionable, return `waiting`, end the turn; Wake Response
  re-derives the gates from current state on each wake. A wake alone never
  authorizes ready or merge — a validated review manifest for the current SHA
  in thread history, or fresh user confirmation, is required.
- Invocation classes are standard in `skill-writing`: policy/craft (default,
  model-invocable), action (`disable-model-invocation: true` + "Use when the
  user runs /x"), automations (not skills — bb automations or plugin watches;
  a skill hands off but never polls or loops). BB ignores the flag, so the
  description phrasing is the only BB guard.
- `agent-selection`: BB is the default orchestrator inside BB — per-child
  `--provider/--model/--reasoning-level`, per-child worktrees, permission
  modes; children never inherit the parent model. Cursor keeps the cast only
  for the operating card's per-role models and the Slack/Grok agent paths.
- `model-selection`: BB is a first-class surface; BB picks are pilots until
  BB-local evidence exists (no BB operating card yet).
- ai-skills profile spec regenerated from installed reality;
  `gullit-skills` consolidated on the github.com source form (cache-clone
  links; the edit → push → `ai-skills update` loop), spec kept minimal
  (source + bare names) for a future npx-skills backend migration.

## Follow-ups

- Validate in real use: first `/end` self-archive; first `pr-watch` wake
  routing to Wake Response; first real cast through `agent-selection` on BB.
- `disable-model-invocation` upstream conversation with BB: incident-driven
  only; a self-started action skill in BB is the evidence that would justify it.
- Watch the npx-skills backend (`ai-skills --backend npx-skills`) and migrate
  when it covers ai-skills-cli ground.
- Doctor leftovers are by design: work-context skills unmanaged (data-boundary),
  `bb-cli` unmanaged (BB-native via `bb skill install-cli-skills`).
- Dotfiles WIP branch `fix/sfw-mise-exec-loop` handed to a dedicated thread
  (see `agent-workspace-` sibling conventions; resolution tracked there).
