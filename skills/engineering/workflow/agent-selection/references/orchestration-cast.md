# Orchestration Cast

Present the cast in **bullets** in chat (default). Use a wide markdown table
only when the user asks for a table or when writing a durable artifact that
benefits from columns. Keep the cast outside any handoff fence.

Surface names: `BB` | `Cursor local` | `Cursor cloud` | `Zed Agent` |
`ACP:<named-agent>` | `Terminal:<cli>`. Never write bare `ACP`.

## Chat format (default)

Lead with one line: mode, remaining scope, commit policy.

Then one bullet per **critical-path** role:

```markdown
- **<Role>** (<block id if any>) — <surface> · **<concrete model>** · effort <n/a|value>
  Fallback: <concrete model or surface alternative>.
  Does: <one line>. Write set: <paths/packages>. Capsule: implement|review|n/a.
  Order: <first | after <Role> | parallel with <Role>>.
```

Optional / deferred roles go under a separate heading **Deferred (not on
critical path)** — do not mix them into the main bullets.

Close with: review fixed point(s), spec/plan paths, when reviews fire.

## Hard presentation rules

- **Concrete model required** for every role. Name a model the **surface**
  actually exposes (user-facing name or slug). `inherit` is allowed only as
  **Fallback**, never as the primary Model cell/line — except Orchestrator,
  which may be `Composer (parent)` / current parent model.
- A cast line names the **lane**; delegating it needs the surface's **qualified
  model ID**. Resolve that ID on the surface before the first spawn and pass it
  only at session creation — see the spawn rules in [../SKILL.md](../SKILL.md).
- If the preferred model is ineligible on the chosen surface (for example an
  employer gateway on Cursor in the current setup), mark `unavailable` and propose a
  surface change — do not invent a slug.
- Reviewers must name a model **different from the writer** when more than one
  is exposed; do not write “≠ writer if available” without picking one.
- **Order must be honest:** use `parallel with` only when work can start at the
  same time on disjoint write sets. If B needs A’s interface or commit, write
  `after <A>` — do not fake parallelism.
- Cast **remaining work only** when the branch is mid-flight. Do not re-list
  completed plan steps as active writers.
- Keep the critical-path cast short (typically ≤6 bullets). Park dual-delivery
  twins, optional worktrees, and speculative roles under Deferred.

## Role heuristics (operational defaults)

Pick only from models the **current surface actually exposes**. If a preferred
model is missing, write `unavailable` and the next best exposed option — do
not invent slugs.

On **Cursor**, name configurations from the operating card in
[docs/model-selection.md](../../../../../docs/model-selection.md)
(Pick table + Cast table). That path resolves only inside the skills
repository; from another project, read the card from the user's skills
checkout or ask. An unreachable card is not a licence to improvise — do not
substitute "strongest coding model" or a leaderboard rank. If the preferred
cell is not exposed (subagent effort is often bound into the slug), take the
next row in the same column and mark the miss.

| Role | Cursor (from the operating card) | Avoid |
| --- | --- | --- |
| Orchestrator | Parent session model | Downgrading while writers use stronger models |
| Implementer | Interactive column for the block's task class | `inherit` as primary; shared write sets; Sol; Opus Extra High/Max |
| Review Spec | Different family from the writer: Opus 5 High if writer is Grok or Muse; Grok 4.7 Extra High if writer is Opus | Same model+transcript as the writer |
| Review Standards | Remaining different family, or Muse Spark 1.3 Max | Merging Standards and Spec into one agent |
| Validation / glue | Background column for the task class | Overspending Opus on Makefile glue |
| Exploration | Main agent + interactive Light row; Luna Extra High only if delegated and substantial | Delegating a small lookup or final synthesis |

On **BB**, resolve each role from the environment's provider catalog (`bb
provider list --environment <id>`, `bb provider models`) and pass
`--provider`, `--model`, and `--reasoning-level` per child at creation;
`--new-environment worktree --base-branch <ref>` gives a writer its own
worktree, and `--permission-mode` bounds its autonomy. Children never
inherit the parent model. No BB operating card exists yet — per
`model-selection`, BB picks are pilots; still name each model concretely
from the catalog.

On **Zed Agent** or terminal agents, use the employer-gateway overlay's cast
card when the gateway is the provider; otherwise use the OpenRouter stage
table in `docs/model-selection.md`. Do not copy Cursor catalog names onto Zed.
Apply the sensitivity filter (risk and sensitivity are separate axes in
`docs/model-selection.md`) before picking any role, including compaction and
subagent models.

Effort: set only when the surface exposes it; otherwise `n/a`.

## Capsule types

- **implement**: goal, decisions, constraints, paths, validation commands (`spawn` template).
- **review**: diff command, commit list, spec/plan paths, standards paths only — see `spawn` review rule. No implementer debug narrative.

## Delegation threshold

One role (orchestrator=implementer) is the default. Add another role only when
its work passes the delegation gate in `../SKILL.md`. Paths alone do not define
write-set independence: artifacts that encode the same evolving decision are a
coupled semantic write set and stay with one writer. Final synthesis remains
with the orchestrator.
