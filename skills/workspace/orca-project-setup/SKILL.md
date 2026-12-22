---
name: orca-project-setup
description: Configure Orca projects and workspaces — Git-repository projects, optional orca.yaml setup/archive hooks, default tabs, quick commands, shared worktree directories, secret names, disposable-worktree cleanup, and bot-first workspace metadata. Use when setting up or standardizing an Orca project, deciding project and worktree layout, adding setup hooks or default tabs, or defining workspace status/comment conventions.
---

# Orca Project Setup

Configure Orca projects so new workspaces come up ready: setup runs when needed, tabs open, unused worktrees disappear, and coordination stays visible.

## Hard Rules

- Default to **one Orca project per Git repository**, each repository registered individually. Folder-projects are legacy/optional shared context for non-repository areas only; do not use them as the default for repository work, and hide them as their repositories get individual projects.
- Keep repo-root `orca.yaml` **minimal and optional**. Create it only when a new worktree needs a reproducible setup step, useful default tabs, or shared directories. Skip it when runtime or repository defaults already suffice.
- Prefer `orca.yaml` for anything shared by the team (setup/archive, default tabs, commands, shared dirs, secret names). Use Orca project settings UI only for local/host-specific overrides.
- Never put secret values in `orca.yaml` or project settings — declare names only; bind values in Orca's vault.
- Apply hooks/default tabs at the narrowest scope: repo level for repo work, folder-project level only for shared context. Do not run install scripts in a folder that is not a repo.
- Workspace status/comment are metadata on the workspace card. They never rename branches or paths and never change code; `displayName` is the rename field.
- Treat worktrees as disposable. They exist for code and PR work and should be governed by automatic cleanup policies: remove merged worktrees, bot/worker worktrees, and old orchestration worktrees, while keeping any worktree with uncommitted changes.
- Use bot-first coordination: a bot groups the chats for a domain or front, with one chat per initiative. Keep shared workflow skills in the global skills layer; never duplicate them inside each bot. A bot carries only its scope, repositories, domain conventions, and guardrails.
- For `.agents/` artifacts (plans, notes, scratch), use `agent-workspace`. This skill owns Orca runtime/project config, not the repo agent-workspace contract.
- Do not enable a setup hook, cleanup policy, or automation you have not tested on a throwaway workspace.

## orca.yaml

At the repository root, only when needed:

- `scripts.setup` — runs once when a workspace/worktree is created (deps, `.env`, pre-commit).
- `scripts.initialize`, `scripts.refresh`, `scripts.archive` — lifecycle hooks; archive cleans external resources.
- `setupAgentStartupPolicy` — `wait-for-setup` (agent waits for setup) or `start-immediately`.
- `defaultTabs` — `{title, command, color?}` entries opened in every new workspace.
- `commands` — quick commands `{name, command, description?, icon?, port?}`.
- `worktree.sharedDirectories` / `worktree.include` — share dirs/files across worktrees (e.g. `node_modules`, `.venv`).
- `secrets` — names-only declarations `{name, description?, required?, stage?}`.

Minimal example:

```yaml
scripts:
  setup: |
    mise install
    pnpm install --frozen-lockfile
defaultTabs:
  - title: tests
    command: pnpm test --watch
worktree:
  sharedDirectories: [node_modules]
```

## Disposable worktrees

- Enable Orca workspace cleanup policies so merged, bot/worker, and old orchestration worktrees are removed automatically and worktrees with uncommitted changes are kept.
- Verify the cleanup policy on a throwaway workspace before relying on it; confirm that uncommitted work survives and that merged or abandoned worktrees are actually removed.
- Do not accumulate long-lived worktrees for task work: one worktree/branch per task, cleaned when the work ends or merges. Context workspaces are for long-lived areas, not per-task branches.

## Coordination model

- Bots coordinate domains and fronts. One chat owns one initiative; keep deliverable and decision state in the bot rather than scattered across ad hoc workspaces.
- A new domain gets its own bot only when it has enough independent, sustained fronts to justify separate coordination. Smaller initiatives stay as chats in the bot that already owns the area.
- Shared workflow skills stay in the global skills layer. Each bot holds only scope, repositories, domain conventions, and limits/guardrails, never copies of global skills.

## Workspace metadata

- `workspaceStatus`: `todo` → `in-progress` → `in-review` → `completed`.
- `comment`: one-line current checkpoint (repro, fix, validation, blocker).
- `unread` / pin: attention flag / keep visible.
- Task workspaces: one per task (own worktree/branch), status and comment updated as it moves. Context workspaces: long-lived areas.

## Procedure

1. Register each Git repository as its own Orca project by default. Reserve folder-projects for legacy/shared non-repo context and hide migrated ones.
2. Create `orca.yaml` only if a fresh worktree needs a reproducible setup step, tabs, shared dirs, or declared secret names; otherwise leave it absent.
3. Test on a fresh throwaway workspace (`orca worktree create ... --setup run`) and check setup output and tabs.
4. Enable and verify worktree cleanup policies: keep uncommitted worktrees; remove merged, bot/worker, and stale orchestration worktrees.
5. Set coordination and workspace metadata conventions (bot scope, one chat per initiative, global shared skills, status/comment format) and report what changed.
