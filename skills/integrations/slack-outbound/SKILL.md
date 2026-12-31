---
name: slack-outbound
description: >-
  Compose, draft, or send Slack messages for a destination audience. Use when
  preparing, drafting, or posting Slack messages, replies, announcements, or PR
  review requests — including when using Slack MCP send/draft tools.
---

# Slack Outbound

Write for the people who will read the message in Slack, not for this chat.

## Hard Rules

- **Speak as the account owner.** Outgoing messages are sent from the user's
  own Slack account, so write in first person (`I/me/my` / `eu/meu`) as the
  user. Never refer to the user/owner in third person by name, handle, role, or
  description inside the message text; third-person references are acceptable
  only for other people.
- Resolve the destination first: channel, DM, or thread (URL, name, or ID).
- Before drafting, read destination context when tools allow: thread parent +
  replies, or recent channel messages. If tools are unavailable, ask for the
  URL/paste or state that the draft is ungrounded.
- Never assume chat-only shared context. Ban: "as we discussed", "the PR",
  "the fix", "the issue" without a public referent (link, ID, or one-line
  restatement a stranger in that channel would understand).
- **No filler openers.** Never start with generic greetings such as
  `"Pessoal,"`, `"Oi pessoal,"`, `"Fala pessoal,"`, `"Galera,"`, `"Hey team,"`,
  `"Hi all,"`, or `"Everyone,"`. Start with the ask or point. Mention an
  `@handle` only when directing the message to a specific person.
- **Ultra-short by default, for every message type** (DMs, thread replies,
  technical alignments, issue/PR pings): 1-2 short sentences, not a 50-word
  run-on stuffed with parentheticals.
- When linking a PR or issue, never restate its body, diff summary, checklist,
  implementation details, obvious math, review comments, or lists of applied
  fixes.
- Never narrate routine check or automation status — e.g. `CI green`,
  `3/3 checks passed`, `plan green`, bot approvals, or diff/plan resource counts
  like `8 add / 0 destroy` — unless something is failing, blocked, or
  non-obvious.
- Only exception for extra detail: an actionable caveat that would mislead the
  reader or cause an error if omitted (mandatory apply ordering, non-obvious
  risk, rollback caveat, or explicit decision required). Keep it to one short
  clause or a thread follow-up.
- Never call a Slack write tool (`slack_send_message`, drafts included) until
  the user has explicitly approved the exact text. Present the destination and
  raw mrkdwn code block through the host runtime's confirmation/approval
  mechanism — preferring a 1-click approval prompt/item when supported, or
  printing in chat otherwise — and stop, including after revising a draft;
  approval covers that one message only and never carries to follow-ups,
  corrections, or other destinations.
- "Send directly" means skip the Slack draft, not skip the review: the text is
  still approved first.
- Send the approved text byte-for-byte. Slack renders mrkdwn: `*bold*`,
  `_italic_`, `•` bullets, raw URLs. Never convert to standard markdown
  (`**bold**`, `-`) before calling `slack_send_message` — even though its
  tool schema says "standard markdown". The local `slack-mcp-stdio` bridge
  posts mrkdwn straight to `chat.postMessage`, so `**bold**` ships as
  literal asterisks.
- Never rely on plain `@username` to ping a user via Slack API:
  `chat.postMessage` renders it as plain text without notification. In
  `slack_send_message`, write user mentions inline as `<@USER_ID|Name>` (e.g.
  `<@U12345678|Alice>`) so the exact User ID is preserved while staying readable
  at a glance; this is an intentional exception to byte-for-byte submission:
  the local `slack-mcp-stdio` bridge strips `|Name`, normalizing
  `<@USER_ID|Name>` → `<@USER_ID>` before posting to `chat.postMessage`.
- On hosted/non-normalizing paths (`slack_send_message_draft` or another
  client), or whenever a raw `<@USER_ID>` / `<!subteam^...>` appears without an
  inline label, put a 1-line legend right above the code block (e.g.
  `Mentions: <@U12345678> = Alice`), including on revised drafts.
- Post-send edits are not a safety net: some workspaces close the edit
  window (`edit_window_closed`), so a mis-formatted message can never be
  fixed or deleted. Pre-send fidelity is the only fidelity.
- The local `slack_send_message` bridge appends an attribution footer by
  default. Pass `show_footer: false` to omit it or `footer: "..."` to
  replace its text for that one message — only when the user asks for that
  message; never vary attribution on your own judgment.
- Apply `publish-safe-links` and `data-boundary` before any draft or send.
- Keep low-level formatting guidance in the Cursor Slack plugin
  `slack-messaging` skill; this skill owns audience, grounding, and brevity.
- Never write GitHub PRs or issues as `#123` or `repo#123`. Include the title
  and the full `https://github.com/<owner>/<repo>/pull/<n>` (or `/issues/<n>`)
  URL. Naming the repo in the sentence does not replace the URL. Do not wrap
  the URL in inline code or otherwise obscure it.
- Deliver the approval preview and any draft as raw Slack mrkdwn inside a fenced code block so copy/paste works as a snippet: plain *bold* bullets, raw URLs, never rendered chat markdown or [text](url) syntax.
- If the message fits in one or two short lines, it must not become a
  paragraph; length needs a reason the reader can act on.

## PR Review Requests

A review request is a ping, not a report. The PR title and description already
carry scope, and the thread already carries the previous context; restating
them turns the channel into a newsletter.

- **Single PR:** short direct ask (do not paraphrase the PR title), then
  `*<PR title>*`, then the raw full URL:

```
Review?
*fix(ci): gate workflow runs to approved PR comments*
https://github.com/<owner>/<repo>/pull/<n>
```

- **Batch of multiple PRs:** one short ask line, then bullets starting with the
  full PR URL followed by the PR title, so every item scans uniformly:

```
Review these 2 infra PRs?
• https://github.com/<owner>/<repo>/pull/<n1> — *feat(infra): add generic artifact registry repo*
• https://github.com/<owner>/<repo>/pull/<n2> — *feat(infra): add release signing KMS keyring*
```

- **Actionable caveat:** include only the short caveat that changes what the
  reviewer must do:

```
Review and apply? (apply the database migration first)
*feat(iam): add service account bindings*
https://github.com/<owner>/<repo>/pull/<n>
```

- **Re-review after fixes:** reply in the existing review thread with one short
  line saying fixes are in and ready for another look, then the PR title and
  full URL. Never repeat review feedback or enumerate fixes applied.
- **First request vs. re-review (anti-noise):** only ask for a re-review or post
  a new ping if a human has already reviewed or there was a material change
  after the original request. Automated or bot-only fix rounds before any human
  review must not trigger a new top-level ping.
- Reply in the existing thread when one covers the same change; never
  re-explain what that thread already says or re-send for a `head_sha` already
  requested.

## Good vs. Bad

Bad — written about the owner in third person:

```
<Owner> will share the token with you once it is ready.
```

Good — written in the owner's own voice:

```
I'll share the token with you once it is ready.
```

Bad — filler opener, restated diff, routine CI/plan status:

```
Pessoal, bom dia! O PR corrige o parsing de headers, adiciona testes de regressão e atualiza a doc. Diff com 4 arquivos (+120/-18), CI verde 3/3, plan 8 add / 0 destroy. Podem revisar?
https://github.com/<owner>/<repo>/pull/<n>
```

Bad — re-review enumerating applied fixes and CI status:

```
Hey team, applied all review fixes (renamed helper, added a test, fixed docs) and CI is green 3/3. Ready for re-review!
https://github.com/<owner>/<repo>/pull/<n>
```

Good — direct single PR request:

```
Review?
*fix: reject malformed headers in parser*
https://github.com/<owner>/<repo>/pull/<n>
```

Good — concise re-review in the existing thread:

```
Fixes are in, ready for another look?
*fix: reject malformed headers in parser*
https://github.com/<owner>/<repo>/pull/<n>
```

## Procedure

1. **Destination.** Identify where it posts and whether it is a new top-level
   message or a thread reply.
2. **Ground.** Read recent destination context. Note what the audience already
   knows and what is still private to this chat.
3. **Audience rewrite.** Lead with the point and apply the brevity rules above.
   Include only: who/what, why it matters here, the next step or ask, and
   clickable public links. Match channel tone from the recent messages, not
   from this conversation.
4. **Ship posture.** Present the exact destination and message through the
   host runtime's confirmation/approval mechanism (prefer a 1-click approval
   prompt/item when supported; otherwise print it in chat) and stop, including
   after revising a draft. Write to Slack only after the user approves that
   exact text, then send it byte-for-byte — no re-formatting pass between
   approval and the tool call. Route: `slack_send_message` directly;
   `slack_send_message_draft` only when the user explicitly asked for a draft.
   Approval never extends to a later message. After send, return the message
   permalink when available.

## Permalinks

A Slack permalink already identifies the destination; parse it instead of
searching by name, which fails for private channels, DMs, and lists the search
index does not cover.

- `.../archives/<channel_id>/p<ts>` gives the channel ID plus `thread_ts`
  (dot before the last six digits: `p1794343236340939` becomes
  `1794343236.340939`).
- `.../lists/<team_id>/<list_id>` gives the list ID directly.
