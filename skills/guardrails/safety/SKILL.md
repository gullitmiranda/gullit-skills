---
name: safety
description: Git, command, Kubernetes, data, workspace, GUI/computer-use, and temporary files safety rules. Use when committing, pushing, using kubectl, handling multi-repo workspaces, driving or automating another app's GUI (Computer Use / orca computer), or performing destructive operations.
---

# Safety Rules

## Hard Rules

- Do not commit unless explicitly requested or authorized by an applicable user or repository policy.
- Do not push unless explicitly requested; never push directly to main/master in shared or organizational repos. In personal repos, pushing directly to `main` is allowed when requested (see `user-preferences`).
- Never commit to main/master unless explicitly requested; personal repos may commit directly to `main` as allowed by `user-preferences`.
- Never run `git reset --hard` without explicit user approval.
- Never add gitignored files to git (`git add`) — at most, show the command for the user to run themselves.
- Never commit files under `.agents/plans/` or `.cursor/plans` — one ignored plan tree; either path may be the real directory and the other a symlink.
- Never execute `kubectl delete` or `kubectl apply`.
- Never drive another app's GUI (Computer Use, `orca computer`, UI automation) without explicit user confirmation, even when it runs in the background; explain what will open or change on screen and wait for approval. Prefer CLI/API or hand the steps to the user. Per-host exceptions must be granted explicitly.
- Do not change git stage without being asked; never commit unstaged changes without explicit request.
- When splitting, stacking, or consolidating work from an existing feature/draft branch, never execute the mission on the source branch. Create a new working branch (or worktree) from the agreed base and treat the source branch as read-only input.
- Before any `git commit` or `git push` in a personal repository, run the data-boundary scan. Do not skip it for notes, docs, or "I'll sanitize later."
- Personal clones reject non-personal author/committer identities on commit and push; do not skip that hook.

## Git

- In repos with Trunk git hooks, close stdin on `git commit` by appending `</dev/null` to prevent hook hangs in pseudo-terminals. If Trunk still appears stuck or logs `Socket closed`, `Connection refused`, or `Daemon stopped`, use `trunk daemon shutdown` only as fallback recovery before retrying the commit.
- Always create feature branches for changes in shared or organizational repos; use `/git-branch` for safe branch creation. `/commit` automatically creates a feature branch when on main/master. In personal repos, committing and pushing directly to `main` is allowed when requested (see `user-preferences`).
- For incremental delivery, branch-split, or PR-stack work, create the delivery branch/worktree before editing anything (see `incremental-delivery/SKILL.md` for the full protocol — slice mapping, cherry-picking, validation per increment).
- When an explicit task or plan contract, or an applicable user or repository policy, authorizes incremental commits, make one well-scoped commit after each completed, validated logical implementation block; do not commit merely per changed file or defer all blocks to a final oversized commit.
- Verify branch before committing; validate conventional commit format; show what will be committed before execution.
- Always create pull requests for main branch changes in shared or organizational repos; use `/pr-create` for safe PR creation; verify the remote branch exists before pushing. Personal repos follow their `AGENTS.md` and may push directly to `main` per `user-preferences`.

## Destructive Operations & Backups

- Always create backups before destructive operations; use git stash for uncommitted changes.
- Use `/git-reset` for safe reset with backup.
- Document recovery procedures and test backup restoration.

## Kubernetes

- Use `/k8s-check` for safe inspection, `/k8s-validate` for manifest validation, `/k8s-diff` for change preview.

## Commands

- Prefer terminal commands over GUI operations when possible.

## Multi-Repository Workspaces

- Always check the current working directory and understand repository boundaries; never assume a single git repository in a multi-repo workspace.
- Verify which repository an operation targets before execution; navigate to the correct repository directory before running git operations.
- When working with staged changes, identify which specific repository they belong to.
- Treat each repository as a separate entity with its own git state.
- Use non-destructive commands first (`git stash`, `git log`) to understand the situation.
- Ask for clarification when workspace structure is unclear; confirm the target repository before running git commands.

## Temporary Files

- Use temporary directories (`./tmp` or system tmp); clean up temporary files after use; never commit them to version control.
