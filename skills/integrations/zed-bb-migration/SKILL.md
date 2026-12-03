---
name: zed-bb-migration
description: Migrate a Zed agent thread into a bb (getbb.app) project as a new seeded thread, preserving origin metadata. Use when the user asks to migrate a Zed thread or conversation to bb, "migrar thread pro bb", or to move Zed threads into bb projects.
---

Migrate Zed agent threads to bb as new seeded threads — a context handoff, not a transcript copy.

## Hard Rules

- The extractor opens the Zed threads DB read-only. Never write to it.
- Every seed starts with the origin metadata block (Zed thread ID, title, workspace folders, dates, branch). It is the only trace back to the source; the full transcript can always be re-read from the Zed DB via the thread ID.
- Default seed is a concise agent-distilled summary. Append the full transcript only when the user asks.
- Single-thread migration means continuity: end the seed with the continuity footer — the bb agent must do a light read-only check of the repo state and reply with a recap plus concrete, ordered next steps. It must not edit files or run anything state-changing; execution only after the user's go-ahead. Use the acknowledge-only footer only for batch migrations, where nobody is about to read the thread.
- Show the user the seed and the project mapping before spawning: a spawn consumes a real agent turn.
- One bb project maps to one repo root; a project's `source` is that repo's checkout on a machine (one per host — sources are NOT multi-root). For a multi-root Zed workspace, target the project of the primary (first) folder, and offer to add the other roots as project folders (`bb project folder add`), which give every project thread read/write access to them. Record every folder in the metadata block regardless.
- End every seed with one of the fixed footers below (continuity by default, acknowledge-only for batch).

## Procedure

1. Identify the thread: `uv run scripts/extract_thread.py list` (newest first; the thread you are in is normally the newest for its workspace). `--folder` filters. Confirm with the user unless they gave the ID.
2. Extract: `uv run scripts/extract_thread.py show <id> --out <file>`, then read the transcript file.
3. Compose the seed file. Metadata block in English; quoted conversation content keeps its original language.

   ```
   # Migrated from Zed

   - Zed thread ID: <id>
   - Title: <title>
   - Workspace (multi-root): <folders, comma-separated>
   - Branch: <branch or none>
   - Created: <created_at> / Updated: <updated_at>
   - Migrated: <today's date>

   ## Context summary

   <goal, key decisions, outcomes, open items, files touched>

   This is migrated context from another editor. Acknowledge it briefly, then run a
   light read-only check of the repo state (a few files or status commands at
   most) and reply with: (1) a short recap of where the work stands, (2) the
   next steps you recommend, in order. Do not edit files or run anything
   state-changing; act only after my go-ahead.
   ```

   Acknowledge-only footer (batch): *"Acknowledge it in one short paragraph, then wait for instructions. Do not use tools or make changes."*

   Full-transcript mode: insert a `## Full transcript` section with the extracted file's content before the footer.
4. Map the workspace to a bb project: `bb project list --json`, match by root path. Create a missing project with `bb project create --name <basename> --root <path> --json` after user confirmation. For a multi-root workspace, offer to add the other roots as project folders (`bb project folder add <projectId> <path>`) so the seeded thread's file tools can read and write them; bb rereads the folder list before every turn.
5. Spawn: `bb thread spawn --project <id> --title "<Zed title>" --prompt-file <seed> --json`. Report the bb thread ID together with the origin metadata.

Decompression uses `zstandard` via uv (PEP 723) with a `zstd` CLI fallback. Thread lookup uses the Zed default profile unless `--db`/`ZED_THREADS_DB` points elsewhere.
