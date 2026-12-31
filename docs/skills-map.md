# Skills Map

This map groups the repository's atomic skills by workflow role. Source paths are nested under `skills/` by primary responsibility.

## Discovery and routing

Use these when the next step or the relevant context is unclear.

- `work-intake`: inspect context, classify artifacts, and select the smallest route.
- `workspace-status`: understand repository boundaries in multi-repository workspaces.
- [`grilling`](../skills/engineering/discovery/grilling/README.md): stress-test a plan or idea with a readable frontier of questions.
- [`grill-with-docs`](../skills/engineering/discovery/grill-with-docs/README.md): challenge a proposal against domain language and durable decisions.
- `agent-selection`: select the right runtime before substantial work.
- `context-capsule`: transfer the smallest useful context across agents or tools.
- `cursor-zed-handoff`: resume work across Cursor and Zed; recommend titles and reversible thread closeout.

## Workspace and planning

Use these to establish the artifact contract or make implementation ready.

- `agent-workspace`: establish or migrate plans, notes, and scratch boundaries.
- `agent-notes`: record durable decisions, research, missions, and coordination knowledge.
- `work-plan`: create or refine one local implementation plan.
- `incremental-delivery`: coordinate multiple independent, reviewable deliveries.
- `model-selection`: compare complete runtime model configurations and defaults.

## Execution and closeout

Use these to implement and assess a ready contract.

- `build-plan`: execute one ready local implementation plan.
- `code-review`: review a fixed change on three independent axes: Correctness & Blast Radius, Standards, and Spec.
- `incremental-delivery`: coordinate multi-increment implementation when needed.
- `work-closeout`: classify a plan or context and perform only confirmed closure actions.
- `end`: end the session by running the hygiene, archiving the plan, and tearing down the finished worktree and branch.
- `quality`: apply checks and output hygiene.

## Skill authoring and evaluation

Use these when creating, auditing, or measuring a skill.

- `skill-writing`: write or audit lean skills with portable format, authoring patterns, and invocation classes.
- `skill-evals`: opt-in eval, benchmark, and trigger-tuning workflow with runtime adapters and an offline review packet.
- Validation: `python3 scripts/validate_skills.py --strict` and `python3 -m unittest discover -s tests -v`.

## Guardrails

Use these whenever their boundary applies.

- `safety`, `git`, and `git-worktree`: repository state, branch, worktree, and destructive-operation safety.
- `data-boundary`: prevent private or context-specific information from leaking.
- `1password`: retrieve secrets with batched, non-interactive `op` calls without exposing values.
- `supply-chain-safety` and `js-supply-chain-safety`: secure package and tool installation; the stricter applicable rule wins.
- `publish-safe-links`: prevent local or unpublished paths from appearing in publishable text.
- `slack-outbound`: compose Slack messages for the destination audience (ground, draft, confirm before send).
- `orca-slack-watch`: watch Slack channels, threads, and DMs from an Orca chat and gate scheduled automations with a precheck cursor.
- `pr`, `pr-delivery`, and `pr-babysit`: pull-request lifecycle work when requested.
- `github-issue`: create GitHub issues with mandatory type and area labels plus a complexity estimate; no assignee by default.

## Default compositions

Ambiguous feature work:

```text
work-intake
-> workspace-status
-> grill-with-docs when decisions need user input
-> work-plan
-> incremental-delivery when multiple independent deliveries are needed
-> agent-selection
-> selected runtime adapter recommends native worktree creation when its path complies with policy
-> git-worktree when isolation is needed
-> optional runtime attachment only after generic Git creation
-> build-plan
-> quality
-> pr when requested
-> work-closeout when the user wants plan assessment or closure
-> end when the session ends
```

Existing ready plan:

```text
work-intake
-> agent-selection
-> selected runtime adapter recommends native worktree creation when its path complies with policy
-> git-worktree when needed
-> optional runtime attachment only after generic Git creation
-> build-plan
-> quality
-> work-closeout
-> end when the session ends
```

Bug or regression:

```text
work-intake
-> establish a reproducible feedback loop
-> work-plan when the fix needs a contract
-> build-plan
-> quality
```

Architecture work:

```text
work-intake
-> workspace-status
-> grill-with-docs
-> work-plan
-> incremental-delivery
-> agent-selection
-> build-plan
-> quality
```
