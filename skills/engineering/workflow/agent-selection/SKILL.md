---
name: agent-selection
description: Recommend the agent cast for a workflow phase—surfaces, models, write sets, and review handoffs. Use before substantial implementation, multi-block plans, parallel workstreams, subagent use, BB child-thread casts, Cursor/Zed selection, or terminal/ACP/Pi-style delegation.
---

# Agent Selection

Choose the lightest execution cast that fits the work. Keep work in the main
agent by default; add roles only when delegation has a concrete benefit.

## Hard Rules

- **Delegation gate:** keep the task in the main agent unless a delegated unit:
  - is independently executable without sharing evolving decisions or context;
  - is large enough that parallelism or clean-context review repays handoff cost;
  - has a bounded, mergeable output and, for writers, a disjoint semantic write set.
  Multiple steps or files do not establish independence. Do not delegate product
  decisions, final synthesis, tightly coupled documentation, or work the main
  agent can complete directly with a few tool calls. This gate still applies when
  another skill recommends or assumes background delegation.
- **Context hygiene overrides the read default:** the main thread is for
  decisions and synthesis, not raw investigation output. Read-heavy phases
  (broad greps, many or large files, unfamiliar subtrees) delegate to a
  subagent that returns a bounded summary, even though reading would not
  otherwise pass the gate — a bounded-summary read is independently
  executable and mergeable by definition. In the main thread, bound any
  single huge tool output (targeted line-range reads, head/tail lines) or
  move it to a subagent.
- **Read-heaviness is often discovered mid-phase, and the trigger still
  fires.** A checklist of targeted verifications can turn into open-ended
  search: repeated greps, patterns that return false negatives, archaeology in
  an unfamiliar subtree. When that happens, stop and delegate the *remainder*
  as one bounded-summary task instead of finishing the dig in the main thread.
  Do not treat the initial classification as settled; having already started is
  not a reason to continue.
- Choose the **orchestration surface** before models. ACP is not a surface —
  write `ACP:<named-agent>`. See
  [references/orchestration-surfaces.md](references/orchestration-surfaces.md).
- **Subagent availability gate:** before recommending or using a subagent,
  check whether the current surface actually exposes a subagent tool (e.g.
  `spawn_agent`, Task tool, background agent). Inside BB the gate is always
  satisfied: `bb thread spawn --parent-self` is the native subagent, with
  per-child model, worktree, and permission mode. If it does not:
  - Say clearly that subagents are not supported in this surface/profile.
  - Recommend a manual alternative: new agent thread, `ACP:<agent>`, terminal
    agent, or a `spawn` the user pastes into another session.
  - Never run the requested work in the current thread proactively. Wait for
    the user to pick an alternative.
  Rationale: "run in background" executed in the parent thread blocks the
  conversation and duplicates work the user expected to happen elsewhere.
- In BB, distinguish ongoing workstreams with their own user discussion from
  short-lived workers that owe one result to a requester. Keep local decisions
  with the owning workstream; reserve the coordinator for decisions that affect
  more than one workstream or change the project plan. Use `spawn` for the
  notification and return route. A cast recommendation does not authorize a launch.
- For independently executable multi-block plans, parallel streams, or
  block/increment review, present an **orchestration cast** using
  [references/orchestration-cast.md](references/orchestration-cast.md) in
  **chat bullets** (default). Each critical-path role gets surface, a
  **concrete primary model** (not vague `inherit`), effort when exposed, write
  set, capsule type, honest order (`after` vs `parallel`), and fallback. A
  coupled multi-step task may use a one-role cast without special pleading.
- **Parallelism is only real when nothing unresolved blocks the write set.**
  Before writing `parallel with`, name the decisions each writer needs (paths,
  pins, names, repo layout). A plan that gates only *install* or *execution*
  still blocks *authorship* when the artifacts must encode fixed values; put
  those writers `after` the cheap decision commit instead of blessing them with
  placeholders — work that must be torn down cleanly cannot absorb guessed paths.
- Recommend only models the surface exposes; if preferred is missing, mark
  `unavailable` and either the next exposed option or a surface change (do
  not invent slugs). Do not leave Model as only `inherit` or
  “≠ writer if available”.
- **Subagent model economics:** apply `model-selection`'s model tier
  preference per role before comparing prices. When spawned subagents inherit
  the parent thread's model (native Zed `spawn_agent`), a looping or parallel
  cast runs at the thread model's price. Prefer the surface's subagent-model
  override (Zed: `agent.subagent_model`) or hand the loop to a separate
  cheaper thread; never leave a long subagent loop on a premium thread model
  when the surface exposes no override. State which model each delegated role
  actually runs on. On BB this is native: each
  child takes an explicit `--provider`/`--model`/`--reasoning-level` at
  spawn — children do not inherit the parent's model — so name the model per
  role in the cast.
- **Boundary-filtered casts need creation-time overrides.** When the privacy
  boundary forbids externally-backed lanes but the surface's subagent default
  carries an external fallback, pass an explicit `model:` when each session is
  created (or an internal-only default for the duration). State which lanes are
  internal-only and whether a frontier lane exists inside the boundary; when it
  does not, name the sensitivity-vs-quality trade instead of silently promoting
  a writer.
- **Spawn model IDs are resolved, never guessed.** The spawn `model:` takes the
  surface's native model ID exactly as the surface exposes it (Zed: the
  `provider/model` ID from `list_agents_and_models` with `is_native: true`).
  A cast card names the *lane*; the surface qualifies it. Read the ID from the
  surface instead of assembling it, and never pass a bare lane slug. On
  BB, resolve IDs from the environment's provider catalog (`bb provider
  list --environment <id>`, `bb provider models`) before the first spawn.
- **Spawn `model:` is creation-only.** A resumed session keeps its creation
  model, so a follow-up with `session_id` must omit `model:`. A failed spawn may
  still return a `session_id` — retry into it as a resume, not a new spawn. Put
  the full task prompt in the initial spawn message; a stub plus follow-up
  demands a second `model:` use that the surface will reject.
- Operational cast defaults live here. On Cursor, fill each role from the
  operating card in
  [docs/model-selection.md](../../../../docs/model-selection.md) — reachable
  only while working inside the skills repository, because the path leaves the
  skill directory. From another project, read the card from the user's skills
  checkout, ask, or name models the surface exposes; do not guess a
  configuration because the card would not open. Durable profile or
  default-model changes use `model-selection` with evidence — do not silently
  change profile defaults from an orchestration sketch.

## Defaults

| Situation | Recommended shape |
| --- | --- |
| Product or architecture decision | User and owning thread; escalate only when the coordinator must decide |
| Domain grilling | User and owning thread |
| Independent multi-block ready plan | Orchestrator + disjoint writers + clean-context reviewers (cast required); inside BB, children via `bb thread spawn` with per-thread model and own worktree; prefer Cursor only when the operating card's per-role models are needed |
| Coupled multi-step work or final synthesis | Main agent; a one-role cast is sufficient |
| Bounded exploration | Main agent for a few targeted reads; read-heavy investigation goes to a subagent with a bounded summary |
| Parallel side question | Subagent only when it passes the delegation gate |
| Side path becomes primary | Fork or new thread; new cast; inside BB `bb thread fork` carries the full context |
| Focused single-block implementation | Current surface; cast may be one implementer row. Fine cast → Cursor; employer gateway/OpenRouter non-negotiable → Zed Agent |
| Block or increment review | Parallel Standards ∥ Spec subagents; review capsules; not the writer transcript |
| Long implementation writer | `Terminal:<cli>` or `ACP:<agent>` as writer when needed; keep orchestration on a surface that can cast, or use manual threads + capsules |
| Harness-driven debugging | Terminal agent or IDE agent |
| CI watch/fix loop | Background watcher or terminal agent; `bb pr-watch` or `orca-pr-watch` wakes + `pr-babysit` wake response, never a polling loop |
| Slack / Grok / work×xAI paths | Cursor local or cloud |
| Tool switch or resume | Apply the `spawn` destination rules; inside BB the thread persists — a follow-up message continues, no capsule |
| Exact history required | Full transcript transfer |

## Procedure

1. Classify the phase (decide / explore / implement / review / handoff).
2. Apply the delegation gate to each proposed role; collapse coupled work into
   the main agent.
3. Pick the orchestration surface from
   [references/orchestration-surfaces.md](references/orchestration-surfaces.md).
4. If delegation remains, check subagent availability; if absent, stop at
   alternatives and wait. When it is available and a role needs an explicit
   model, resolve that model's ID on the surface before the first spawn.
5. Build and emit the smallest honest cast. For an authorized handoff, a
   native subagent prompt is the capsule. Use `spawn` for BB delivery or
   manual transfer. Show a fenced capsule in the conversation's language
   only for manual transfer or an explicitly requested preview.

## Output

State autonomy mode, why the cast fits, context to transfer, and expected
return in normal Markdown (not a fence). For every delegated role, state its
independence and expected benefit. A cast is mandatory for independent
multi-block, parallel, or review work; it may contain one role for coupled work.
