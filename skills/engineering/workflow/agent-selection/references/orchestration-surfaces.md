# Orchestration Surfaces

A **surface** is where the cast lives (orchestrator), not a model and not a
protocol. Choose the surface before picking models. ACP is never a surface by
itself — name `ACP:<agent>` (for example `ACP:claude-code`).

Skill **content** may be shared across agents via symlinks. Do not assume
identical **wiring**: ACP external agents do not inherit Zed profiles/skills;
Cursor rules and Zed settings remain agent-exclusive.

## Capability matrix

| Capability | BB | Cursor Local | Cursor Cloud | Zed Agent | `ACP:<agent>` | `Terminal:<cli>` |
| --- | --- | --- | --- | --- | --- | --- |
| Fine cast (per-role model, Task/spawn) | **Strong (native)** — per-child `--provider/--model/--reasoning-level`, per-child worktree, permission mode | Strong | Strong | Weak (manual threads) | Owned by the named agent | CLI-dependent |
| Parallel / background | **Strong** — independent child threads, `bb thread wait`, background tasks, parent notifications | Strong | Strong | Thread parallel yes | Thread parallel yes | Yes, outside IDE |
| Custom / employer gateway providers | Yes (custom models) | No in current setup | No in current setup | Yes | Only if that agent talks to the gateway | Yes if CLI points at gateway |
| OpenRouter / multi-provider | Yes (custom providers) | Cursor catalog only | Cursor catalog only | Yes | Agent-dependent | Yes |
| Slack / Grok Bot / work×xAI paths | No | Yes | Yes | Not the center | No | No |

"Employer gateway / No in current setup" on Cursor means **eligibility today**: the
employer `llm-gateway` is not reachable as a Cursor agent provider without
their server path. Revisit if BYOK/OpenAI-compatible Cursor routing appears.

## Decision rules (provisional)

1. Inside BB, **BB is the default orchestrator**: per-child models, per-child
   worktrees, and wake-based watching are native. Leave BB only for a
   capability it lacks (for example the Slack/Grok agent paths).
2. Need a fine cast (multi-role, clean review, background) and not inside BB →
   **Cursor** as orchestrator.
3. An employer gateway or OpenRouter model is non-negotiable → **BB**, or
   **Zed Agent** / Terminal; accept manual cast + capsules.
4. ACP on Zed → pick a **named** agent; orchestration stays human/weak unless
   that agent exposes its own cast tools.
5. Slack / Grok / work×xAI agent paths → **Cursor** (local or cloud).
6. Never promote a Cursor model default as a Zed/gateway default without a
   pilot on that surface.

## Related

- Cast format: [orchestration-cast.md](orchestration-cast.md)
- Durable model config / pilots: `model-selection` (surface is precondition)
