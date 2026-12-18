---
name: orca-project-setup
description: Configure Orca projects and workspaces — orca.yaml setup/archive hooks, default tabs, quick commands, shared worktree directories, secret names, and workspace metadata. Use when setting up or standardizing an Orca project, adding setup hooks or default tabs, or defining workspace status/comment conventions.
---

# Orca Project Setup

Configure Orca projects so new workspaces come up ready: setup runs, tabs open, and the sidebar reflects work state.

## Hard Rules

- Prefer repo-root `orca.yaml` for anything shared by the team (setup/archive, default tabs, commands, shared dirs, secret names). Use Orca project settings UI only for local/host-specific overrides.
- Never put secret values in `orca.yaml` or project settings — declare names only; bind values in Orca's vault.
- Apply hooks/default tabs at the narrowest scope: repo level for repo work, folder-project level only for shared context. Do not run install scripts in a folder that is not a repo.
- Workspace status/comment are metadata on the workspace card. They never rename branches or paths and never change code; `displayName` is the rename field.
- For `.agents/` artifacts (plans, notes, scratch), use `agent-workspace`. This skill owns Orca runtime/project config, not the repo agent-workspace contract.
- Do not enable a setup hook or automation you have not tested on a throwaway workspace.

## orca.yaml

At the repository root:

- `scripts.setup` — runs once when a workspace/worktree is created (deps, `.env`, pre-commit).
- `scripts.initialize`, `scripts.refresh`, `scripts.archive` — lifecycle hooks; archive cleans external resources.
- `setupAgentStartupPolicy` — `wait-for-setup` (agent waits for setup) or `start-immediately`.
- `defaultTabs` — `{title, command, color?}` entries opened in every new workspace.
- `commands` — quick commands `{name, command, description?, icon?, port?}`.
- `worktree.sharedDirectories` / `worktree.include` — share dirs/files across worktrees (e.g. `node_modules`, `.venv`).
- `secrets` — names-only declarations `{name, description?, required?, stage?}`.

```yaml
scripts:
  setup: |
    mise install
    pnpm install --frozen-lockfile
  archive: |
    docker compose down --remove-orphans
setupAgentStartupPolicy: wait-for-setup
defaultTabs:
  - title: dev
    command: pnpm dev
  - title: tests
    command: pnpm test --watch
worktree:
  sharedDirectories: [node_modules]
```

## Workspace metadata

- `workspaceStatus`: `todo` → `in-progress` → `in-review` → `completed`.
- `comment`: one-line current checkpoint (repro, fix, validation, blocker).
- `unread` / pin: attention flag / keep visible.
- Task workspaces: one per task (own worktree/branch), status and comment updated as it moves. Context workspaces: long-lived areas.

## Procedure

1. Decide scope: repo (`orca.yaml`), folder project, or local host setting.
2. Write the minimal `orca.yaml` first (setup + one or two `defaultTabs`).
3. Test on a fresh workspace (`orca worktree create ... --setup run`) and check setup output and tabs.
4. Set workspace metadata conventions (statuses, comment format) and report what changed.
