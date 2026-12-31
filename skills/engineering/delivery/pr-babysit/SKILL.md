---
name: pr-babysit
description: Watch PR heads, triage scoped conflicts and CI failures, make each PR ready or merge it only when the reviewed head SHA is green, and reconcile the local base after confirmed merges. Use for explicit PR monitoring, readiness, or merge workflows, or to respond to a watcher wake (`bb pr-watch` or `orca-pr-watch`) on this thread's PR.
disable-model-invocation: true
---

# PR Babysit

Keep pull request revisions moving toward merge-ready without acting on a stale, unreviewed, or integrity-unknown head.

Apply `gh-profile` before GitHub and remote Git operations. Apply `pr` when synchronizing PR metadata or resolving review comments. Do not bypass branch protection, required checks, or repository merge-queue policy (except via `--admin`, below).

## Interface

```text
/pr-babysit <pr-url> [<pr-url> ...] [--ready] [--merge] [--solo] [--admin]
```

- `<pr-url>`: one or more open PR URLs; each is watched and triaged independently with its own result.
- `--ready`: when green, convert from draft to ready for review.
- `--merge`: when green, merge. Implies `--ready` (convert first, keep watching the same SHA — some required checks only run once ready — and merge only after they succeed). Never a default.
- `--solo`: user is sole reviewer (solo repository). Waives only the human-review gate (review manifest); every other condition still applies. Report `solo` as review mode in the result so the bypass is auditable.
- `--admin`: for a non-stacked PR, merge with `gh pr merge <n> --admin --merge`, bypassing branch protection (required reviews, required checks). Stacked PRs must use `gh-stack`'s merge path. Only valid with `--merge`; requires admin permission. **Never proactive**: use only on explicit user request — do not suggest it when protections block a merge; report the blocker and wait. Intended for sole-maintainer repos where protection cannot be satisfied otherwise. Report `admin` in the result.

`--ready` and `--merge` are cumulative steps, not exclusive modes; with neither, the run only watches and repairs. They are allowed only when expected and reviewed SHAs match (in practice a `pr-delivery` handoff) or when `--solo` was passed. Watching multiple PRs without manifests and without `--solo` is watch-only for all of them.

Internal arguments for the `pr-delivery` handoff (normally produced by that skill, single-PR invocation only):

- `--expected-head-sha <sha>`: exact remote head this run may observe or repair. Defaults to the PR's current remote head, fetched at entry.
- `--reviewed-head-sha <sha>`: latest head SHA completed by a review session. Required for `--ready`/`--merge` unless `--solo`.
- `--review-manifest-json '<serialized-manifest>'`: completion record created by `pr-delivery` per `pr-delivery/review-manifest.md`. Required for `--ready`/`--merge` unless `--solo`.
- `--on-green watch|ready|merge`: legacy alias (`ready` → `--ready`, `merge` → `--ready --merge`). Prefer the flags.

## Entry Gate

For each PR, before watching or changing anything:

1. Confirm the PR is open and belongs to the intended repository and branch.
2. Fetch current head SHA, base SHA, draft state, merge state, required check status, and active unresolved threads. When `--expected-head-sha` was not provided, pin the fetched head as expected.
3. If current head differs from expected, return `stale-head`.
4. If a reviewed head SHA is known and differs from expected, return `needs-delta-review`. A non-reviewed head cannot become ready or merge.
5. For `--ready`/`--merge` without `--solo`, validate the review manifest: PR URL and expected/reviewed SHAs match; completion is `complete`; review mode is `guarded` or `strict`; integrity verified from pre- and post-review snapshots pinned to this SHA; at least one reviewer session, each with `status: reviewed`, a terminal successful result, and `reviewed_head_sha` equal to the expected SHA. Absent or invalid manifest → `blocked` without watching or changing the PR. With `--solo`, skip and record review mode `solo`.
6. The serialized manifest is evidence the parent completed all review sessions. This skill must never be started in parallel with them.

## Watching: Delegated, Not Looped

Observe only the current expected head. Re-check its SHA before every remote mutation and after any watch returns.

When a PR watcher is available (`bb pr-watch` inside BB or `orca-pr-watch` in Orca), do not block on CI: once everything actionable is done and checks are pending, end the turn and let the watcher wake this thread on real transitions (checks failed/green, approval, review, merged, closed). Ensure the PR is bound to this thread with the active watcher (`bb pr-watch` derives the watch automatically while the environment's PR is open; `orca-pr-watch add <pr-url>` binds it in Orca), verify with `bb pr-watch list` or `orca-pr-watch list`, and apply the Wake Response rules on each wake. Only when the user explicitly asks to wait synchronously, or when no PR watcher is available, use native GitHub watch commands within one bounded budget; if that budget expires with checks pending, return `timed-out` without restarting the budget or canceling remote runs.

One invocation owns exactly one head SHA. Draft→ready conversion does not end the run (SHA unchanged). Any scoped fix that creates a new SHA ends this run's authority to ready or merge: return `needs-delta-review`; `pr-delivery` reviews the delta; only a new invocation pinned to the new SHA may proceed.

### Merge Conflicts

Resolve only when the intended result is clear from the PR and base branch. If intents conflict, abort and return `needs-decision` with the conflicting files and intent question.

### Active Comments

Inspect active unresolved threads only; read each comment body and the minimum location/URL needed to act.

- Fix valid, high-confidence bugs or regressions within this PR's scope.
- Valid comment requiring a product, API, migration, security, or design decision → `needs-decision`.
- Invalid or intentionally out-of-scope comments: reply with a short factual rationale; resolve the thread only when repository policy permits.
- Follow the `pr` skill's targeted review-comment resolution rules.

### CI

Fix only failures caused by this PR, only with scoped changes. Never alter a CI workflow or make unrelated changes to make a check pass. For a merge-blocking failure that appears unrelated, first check whether the branch is behind base; merge or rebase only if conflict resolution and intent are clear. Otherwise return `blocked` with the failure evidence.

## Wake Response

A watcher wake (`bb pr-watch` or `orca-pr-watch`) is input only and grants no autonomy; it does not carry this skill's invocation arguments. On each wake:

1. Re-derive the gates from current state: fetch head SHA, check state, review decision, unresolved threads. A wake about a head other than the expected one returns `stale-head`.
2. Triage under the rules below (Merge Conflicts, Active Comments, CI) with the same scope limits. Mutations end this head's authority as usual.
3. Ready or merge only when a validated review manifest for the current head SHA already exists in this thread's history (the `pr-delivery` pipeline) or the user re-confirms in the wake turn; a wake alone never authorizes ready or merge.
4. If the PR is open, non-draft, mergeable, required checks are green, `reviewDecision` is `CHANGES_REQUESTED` or `REVIEW_REQUIRED`, and the current `head_sha` has not been notified, run Human Re-Review Handoff instead of ending silently in `waiting`.

## Mutation Barrier

Any source change, conflict resolution, base integration, commit, or push creates a new head SHA. After such a mutation:

1. Run applicable targeted and project quality checks before committing and pushing. If a required check fails, return `blocked` with the evidence rather than pushing a known-bad revision.
2. Push and fetch the new remote head SHA.
3. Synchronize PR metadata if the diff or validation evidence changed.
4. Return `needs-delta-review` with `previous_reviewed_head_sha`, `current_head_sha`, and the validation evidence.
5. Do not convert to ready and do not merge.

`pr-delivery` must then run a new fixed-revision review in its selected mode, wait for every reviewer, verify fixed-SHA integrity before and after review in both modes (plus the technical child boundary in `strict`), build a matching serialized manifest, and call this skill again with the new SHA as both expected and reviewed.

## Green Actions

Proceed only when all hold for the same SHA: current remote head equals expected; all required checks successful; PR mergeable with no unresolved blocking threads or conflicts; no watcher action created a newer revision; no decision pending. For `--ready`/`--merge`, additionally require expected == reviewed with a validated manifest recording at least one completed reviewer for this SHA, or `--solo`.

Then apply in order:

1. `--ready`: convert draft to ready. Stop first if an active auto-merge request or repository automation could merge unexpectedly. After converting, keep watching the same SHA (some checks only start once a PR leaves draft).
2. `--merge`: merge only after all prior conditions and repository protections are satisfied, including checks that started after ready conversion. Respect merge queues; never override protections. Always pass the method explicitly, chosen per `pr` › Merge Method: `gh pr merge <n> --merge` for a non-stacked PR, never a bare `gh pr merge`, which falls back to the repository default and can squash. For a non-stacked PR, `--admin` uses `gh pr merge <n> --admin --merge` only when explicitly requested; stacked PRs use `gh-stack` with an explicit `--merge-method` and report `admin` there.
3. After the merge command returns, re-query the PR and continue only when its state is `MERGED`. Apply the `pr` skill's post-merge local reconciliation before returning `merged`. If the PR is queued or its state is otherwise not `MERGED`, do not update the local base as if the merge had landed.

If required checks are green and the PR still awaits human review (`CHANGES_REQUESTED` or `REVIEW_REQUIRED`) for this SHA, run Human Re-Review Handoff before returning `waiting`.

If checks are in progress: when a PR watcher is available, return `waiting` and end the turn — the Wake Response re-enters here on the next transition. Synchronously, keep watching the same SHA. If they fail, triage under the CI rules. Stop and report when the failure cannot be safely fixed within scope or progress stops.

## Human Re-Review Handoff

Propose re-review only when all hold for the current `head_sha`: PR is open, not draft, mergeable, required checks are green, `reviewDecision` is `CHANGES_REQUESTED` or `REVIEW_REQUIRED`, and this SHA has not yet been notified. Never let such a PR stop silently in `waiting`.

1. Resolve the destination in order: local tracking Item/thread metadata → optional public review-destination line in the PR body → configured repo/workspace default. If none exists, still prepare the draft and ask where to post.
2. Prepare a short Slack draft per `slack-outbound`: reply in the existing review thread when there is one with one short line saying fixes are in and ready for another look, plus the PR title and full PR URL; never enumerate fixes or narrate routine CI. When an automated reviewer covers the repo and its verdict would block human review, state whether it has arrived or is still pending.
3. Identify the human reviewer(s) who requested changes. Propose re-requesting their review on GitHub (for example `gh pr edit <n> --add-reviewer <login>` or GitHub Re-request review) together with the Slack draft in the same approval prompt/Item. If no reviewer can be identified, ask.
4. Show the exact raw Slack mrkdwn and GitHub re-request action to the user and ask for explicit one-click approval (for example, approve the draft/action or move the tracking Item to a `Needs you` state). Never send or re-request directly; execute each only after the owner explicitly approves that exact action, and never carry approval over to another message or action. `slack-outbound`'s approval rule is unchanged.
5. After an approved send, record the notified `head_sha` in the local tracking Item/context so the same commit is never pinged twice. Keep private destinations (DM, restricted channel, bot rule, last-notified SHA) in local context only, never in the public PR body.

## After a Confirmed Merge

Apply `pr`'s post-merge local reconciliation:

- Return `merged` only when local synchronization succeeds.
- Return `merged-local-sync-blocked` with the exact blocker and next safe action
  when the remote merge succeeds but local reconciliation cannot.
- For stacked PRs, use `gh-stack` and verify its sync result and stack state.

## Result Contract

Return one of:

- `green`: expected reviewed SHA is green; include the requested steps.
- `needs-delta-review`: a mutation created a new head needing review before readiness or merge.
- `needs-decision`: a user decision is required.
- `stale-head`: another actor changed the PR head.
- `blocked`: CI, conflict, policy, review-integrity, or external condition cannot be safely resolved.
- `waiting`: a PR watcher is available, everything actionable is done and checks are pending; the turn ends and the watcher (`bb pr-watch` or `orca-pr-watch`) wakes this thread on the next transition.
- `timed-out`: checks did not settle within the active watcher limit (synchronous watch only).
- `queued`: the merge was accepted or queued, but the PR is not yet `MERGED`; local base synchronization was not attempted.
- `merged`: only after explicit merge mode succeeds and post-merge local reconciliation succeeds.
- `merged-local-sync-blocked`: the remote merge succeeded, but local reconciliation could not safely complete.

Always include PR URL, current head SHA, reviewed head SHA (or `none`), review mode, check summary, changes made, `local-sync` status, and next safe action. Multiple PRs: one result per PR.

Arguments: $ARGUMENTS
