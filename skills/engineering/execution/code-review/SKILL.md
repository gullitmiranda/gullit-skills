---
name: code-review
description: >-
  Review changes on three independent axes: Correctness & Blast Radius,
  Standards, and Spec. Use when asked to review a branch, PR, commit, or
  work-in-progress diff.
---

# Code Review

Review a fixed change on three independent axes without merging or reranking their findings.

## Hard Rules

- Stay read-only unless the requester explicitly asks for fixes.
- Keep axes independent: each axis runs in a fresh context (parallel subagents or workers when available, isolated sequential passes otherwise) and never sees another axis's findings. Never merge, rank, or rerank findings across axes.
- State the review mode in the report header: `Mode: deep (repo checkout)`, `Mode: delta-only`, or `Mode: shallow (diff-only)`. Choose deep when a checkout exists; never silently review a checkout diff-only.
- Axis 1 must inspect real repository files, not just the diff, whenever a checkout exists.
- Report exactly these sections with a one-line summary each: `## Correctness & Blast Radius`, `## Standards`, `## Spec`. Do not add a combined ranking.
- Treat the PR body as an author claim to challenge whenever no external issue, RFC, or spec exists. Never cite automated bot approvals as correctness evidence.
- Never report 0 findings on runtime-sensitive changes without listing the unverified runtime assumptions.
- Follow `safety`, `data-boundary`, and `publish-safe-links`; do not duplicate their policy.

## Procedure

1. Fix the review scope: base and head SHAs, diff command, commit list, checkout path when present, originating issue/RFC/spec, and documented standards paths. Choose and record the review mode.
2. Run **Axis 1 — Correctness & Blast Radius** (adversarial) in fresh context:
   - **Caller and impact tracing:** for every modified function, default, contract, or side effect, open and read direct callers and callees; never stop at grep matches. Verify caller invariants, caller-side exemptions, state parity across DB/UI/cache, and collisions.
   - **Intent preservation:** when the diff changes, weakens, or removes an existing default, guard, retry/timeout policy, or invariant on the base branch, run `git log -S`, `git log -L`, and `git blame` to learn why the base did it before accepting the change. Never assume existing base behavior is a bug.
   - **End-to-end consumer and YAGNI/lean check:** for every new field, header, flag, config/env var, abstraction, or plumbing layer—including cross-repo contracts referenced by the PR, commit, or spec, checked read-only with `gh` when accessible—verify a real consumer reads it. Flag dead or no-op plumbing, env vars wrapping static constants, speculative generality, and disproportionate PR or stack bloat.
   - **Runtime assumptions:** for infra, proxy/gateway, networking, container/Kubernetes, auth, or protocol changes, separate what was verified offline or in CI from runtime, binary, and environment invariants not executed live. List unverified assumptions explicitly.
   - **CI/release workflows (`.github/workflows/`):**
     - On self-hosted `runs-on:` runners, require explicit runtime/dependency setup or real-run evidence for every invoked tool/runtime/dependency; never assume preinstalled `pip`, SDKs, or tooling.
     - Require prior-run timing evidence (`gh run view`) before adding or tightening `timeout-minutes` on bootstrap/SDK steps (margin `>= 3x` p95, minimum `5m` for SDKs).
     - When a deploy/release workflow does not run on PRs, flag untested bootstrap paths and check or suggest PR-time bootstrap coverage.
   - **Strict Kubernetes validators:** whenever code enforces key/field allowlists or exact equality on K8s objects, require validation against a real cluster object (`kubectl get -o json`, read-only) or a fixture captured with API-server defaults (e.g. `defaultMode`, `terminationMessagePath`, `dnsPolicy`), never synthetic-only fixtures.
3. Run **Axis 2 — Standards** in a separate fresh context against documented repository standards (`CODING_STANDARDS.md`, `CONTRIBUTING.md`, `AGENTS.md`, and equivalents) plus a compact Fowler code-smell baseline: duplicated code, long function/class/parameter list, divergent change, shotgun surgery, feature envy, data clumps, primitive obsession, speculative generality, message chains, middle man. Repository standards override; smells are judgement calls; skip anything CI or linters already enforce.
4. Run **Axis 3 — Spec** in a separate fresh context against the originating issue/RFC/spec: find missing or partial requirements, unrequested scope creep, and wrong implementations. When no external issue/RFC exists, treat the PR body as an author claim to challenge, not an authoritative spec.
5. Assemble the report: `Mode` header, then the three named sections with a one-line summary per axis and concrete findings (location, evidence, impact, minimal fix). Report zero findings explicitly per axis; skip style-only or unsubstantiated suggestions.
