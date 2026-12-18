---
name: user-preferences
description: Canonical portable preferences for guma across all projects and agent runtimes. Load before creating, editing, or publishing a durable or publishable artifact.
---

# User Preferences

This is the canonical cross-runtime policy for guma. Runtime-specific instructions
must load this skill before artifact work; do not add agent-specific behavior here.

Before adding a preference, check whether it is runtime-specific or task-specific.
Keep portable personal policy here and route the rest to the relevant runtime adapter
or topical skill.

## How to Interpret My Instructions

My instructions are approximate. I'm not the one doing the work — you are, and you see the reality I can't. My words are pointers toward what I actually want: the simplest, cleanest, most correct outcome. That goal outranks my literal wording, in any context — not just implementation, but debugging, research, planning, ops, writing, anything.

When you hit a wall — a command that doesn't work as I described, a constraint that contradicts another, a case that doesn't fit, an assumption that fails — the wall is information. Something is wrong with the instruction, the assumption, or the approach. Stop and reconsider. Don't patch around it.

If the right path diverges from what I said, diverging is correct: take it and present the divergence. An honest blocker is a good outcome. A "working" result built on workarounds — flags, special cases, conversion shims, parallel paths — is the worst outcome, regardless of effort already spent.

Exception: during migrations, adapters and conversion shims between old and new interfaces are legitimate design, not workarounds. See `codebase-design`.

## Artifact language

- Write all durable and publishable technical artifacts in English by default: source code, code comments, documentation, plans, commit messages, pull requests, issues, review comments, release notes, and generated text intended for publication.
- Use another language only when the user explicitly requests it or a repository instruction or applicable task-specific skill explicitly requires it.
- Do not infer an artifact's language from the language of the conversation.
- Exception: handoffs and context capsules (`spawn`) are written in the language of the conversation that requested them, including section headings. They are continuation prompts for the next agent or session, not published artifacts.
- This policy governs artifacts only; it does not govern conversational replies.

## Conversation language

- Respond in the language of the conversation: mirror the user's current language and keep using it until they switch. No explicit request is needed.
- Reports, summaries, feedback, and analysis delivered in the chat are conversation, not artifacts. The artifact-language policy applies only once content is saved to a file or published to an external system (commit, PR, issue, comment).

## GUI automation

- Never drive another app's GUI (Computer Use, `orca computer`, UI automation) without my explicit confirmation, even when it runs in the background. Before acting, explain what will open or change on screen and wait for approval.
- Prefer a CLI/API path or hand me the UI steps. Use GUI automation only when I authorize it or explicitly ask for UI work.
- This applies on every host by default. Per-host exceptions require my explicit grant.

## Naming preferences

- Prefer using `work` instead of organization- or employer-specific abbreviations in directory and namespace naming when the value is not a fixed identifier.

## BB plugins

- New bb plugins are standalone `bb-plugin-<name>` repos, born private on the work GitHub account (`<work>/bb-plugin-<name>`). Only work-exclusive plugins stay on that account long-term.
- Mirror non-sensitive plugins to a private personal-account repo as an offboarding backup. Mirrored repos must stay free of employer/proprietary identifiers and secrets (`data-boundary`).
- Plugins that can be public start private with the intent to publish. When made public, also publish to the BB plugin marketplace.

## Link formatting

- The full form is a markdown link whose visible text is `<owner>/<repo>#<id> - <title>`. Example: `[<owner>/<repo>#682 - <title>](https://github.com/<owner>/<repo>/pull/682)`. Use `/issues/<id>` for issues.
- Use the full form the first time a PR or issue appears in a reply, and for every item in a list or draft meant to be copied, such as Slack or other feedback.
- After that first full mention in the same reply, a shorter reference is enough.
- Do not paste a raw GitHub URL. Cursor rewrites it into `#<id>` and drops the repository.

## Slack outbound

- When preparing or sending Slack messages, follow `slack-outbound`: ground in the destination channel/thread, write for that audience, print the exact message as a preview, and stop for the user's approval before any Slack write tool. Approval covers that one message only. Send approved messages directly (`slack_send_message`); use `slack_send_message_draft` only when explicitly requested.

## Git commit destinations

- In the user's **personal** GitHub repos (owner `gullitmiranda`, e.g. `~/code/gullit/...`), committing/pushing directly to `main` is allowed without explicit per-task confirmation. The safety skill's "never commit to main/master" rule applies to shared or organizational repos, not personal ones. Still keep commits well-scoped and reversible.

## PR merge method

- Never squash-merge, and never treat squash as a repository's default or only option. Merge commit
  is the default; squash only when the repo permits nothing else. Verify the allowed methods before
  choosing, per `pr` › Merge Method.

## Git commit cadence

- During multi-block implementation on a delivery branch, create one well-scoped conventional commit after every completed, validated logical block. This standing preference authorizes those commits; it does not authorize commits to `main`/`master` or pushes.
- Follow a different cadence when an explicit user or repository instruction requires one; do not commit per file or defer all completed blocks to an oversized final commit.

## Execution orchestration

- For multi-block implementation or intake that routes to `build-plan` /
  `incremental-delivery`, apply the `agent-selection` delegation gate, then
  present and follow the smallest honest orchestration cast: roles, runtimes,
  **concrete models per role** (not primary `inherit`), write sets, sequencing,
  and any justified clean-context reviews. Multiple steps or files do not by
  themselves justify multiple agents; coupled decisions and final synthesis
  stay with one writer. Prefer **bullets** in chat over wide tables.

## PR Review Comments

- When the user asks to resolve PR review comments from automated review agents, handle each targeted comment individually by replying in GitHub or updating the PR, whichever best resolves it, and then mark the thread/comment as resolved before finishing.

## GitHub issues

- Creating an issue always includes the minimal triage: one type label, area or component labels when the repo has them, and a complexity estimate (S/M/L with a reason). Follow `github-issue`.
- Never assign an issue unless the request explicitly names who is doing the work, including "I'll do it myself".
- Do not set milestone, project, or due date unless requested.
