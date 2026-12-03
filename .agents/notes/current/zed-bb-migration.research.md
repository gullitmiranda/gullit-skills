# zed-bb-migration research: Zed threads to bb

Status: active - skill shipped and validated end-to-end; batch extension open.

## Skill

- Lives at `skills/integrations/zed-bb-migration/` in this repo (SKILL.md + `scripts/extract_thread.py`), installed globally via ai-skills (agents/claude symlinks, cursor materialized copy).
- Flow: extractor reads the Zed `threads.db` read-only (zstd; `folder_paths` is newline-separated, not JSON; column set varies across Zed versions). Seed = origin metadata block (Zed thread ID, title, workspace folders, dates, branch) + agent-distilled concise summary + continuity footer (light read-only state check, reply with recap and ordered next steps, no edits or state changes without go-ahead; acknowledge-only footer is for batch). One bb project per repo root; multi-root Zed workspace maps to `bb project folder add` for the other roots; spawn with `bb thread spawn --prompt-file`.
- Rationale for the continuity footer: single-thread migration implies continuation, so the first turn must deliver next steps grounded in current repo state; only batch migrations need the passive acknowledge-only default.

## bb data model (verified 2026-12-02, bb CLI)

- Project = one root path; `bb project create` dedupes by root and requires a path (root need not be a git repo).
- Project `sources` are the repo's checkout per host - one per host, not multi-root (second local path fails with `project_source_host_conflict`).
- Multi-root = project folders (`bb project folder add <projectId> <path>`): every project thread on that machine can read and write them; bb rereads the list before every turn; enforcement is per provider (Claude Code/Codex get them in sandboxes, ACP agents as additional directories, Pi runs with full access). A folder must not be, contain, or sit inside the checkout.
- Environments decide where threads run (project checkout, worktree, personal workspace); `bb thread spawn --environment` accepts an existing environment ID or an unmanaged workspace path.
- No transcript import exists: a thread always starts with a prompt, and a spawn consumes a real agent turn.

## First migrations (reference)

- "Migrating Zed workspaces and threads to bb": Zed `869577ea` -> bb `thr_eiuxik9496` in project `gullit-skills` (`proj_9ppfevpd7i`), workspace multi-root recreated as 9 project folders (nested roots covered by their parent).
- "Tailscale Services HA para Who-Is Gateway": Zed `c237d6f7` -> bb `thr_v63jvtwm6i` in project `ai`, migrated from inside the source thread.

## Follow-ups

- Batch migration: all threads of one workspace (extractor already supports `--folder` filtering); needs the acknowledge-only footer and spawn pacing.
- Watch whether the chosen bb provider enforces project folders as expected in practice; adjust the procedure with evidence if not.
