# CLI Reference

## Targets

- Slack URL: `https://<workspace>.slack.com/archives/<CHANNEL>` for a channel,
  or `.../archives/<CHANNEL>/p<16digits>` for a message (the `p` timestamp
  becomes `<seconds>.<microseconds>`). A `thread_ts` query parameter takes
  precedence, and `cid`, when present, must be a valid channel id.
- Short form: `<CHANNEL>` or `<CHANNEL>:<thread_ts>` for public channels (`C...`),
  private channels and MPDMs (`G...`), and DMs (`D...`).

## Commands

All subcommands accept `--store <path>` to override the watch store:

```bash
orca-slack-watch add <target> [--session <orca_session_id>] [--once]
    [--ttl <duration>] [--from <user>,...] [--contains <text>]
    [--ignore-self | --include-self] [--interval <sec>] [--note <text>]
    [--json]
orca-slack-watch list [--json]
orca-slack-watch remove <watch_id|target> [--json]
orca-slack-watch poll [--dry-run] [--once] [-v] [--json]
orca-slack-watch check <target> --state-key <key> [--max-hub-age <sec>]
    [--from <user>,...] [--contains <text>]
    [--ignore-self | --include-self] [--fire-on-baseline] [--json]
    [--hub-state <path>] [--check-state <path>]
```

- `add`: binds the watch to `$ORCA_AGENT_SESSION_ID` unless `--session` names
  another Orca session. `--ignore-self` is the default and resolves the
  authenticated user via `auth.test`, cached in the store. `--interval` defaults
  to 60 seconds. `--ttl` accepts values such as `30m`, `4h`, or `7d`. `--once`
  removes the watch after the wake is delivered. `add` records the newest
  current timestamp as a baseline with a minimal read, so historical messages
  never fire. Baseline network calls happen outside the watch-store lock.
- `poll --dry-run`: never creates `.lock` files, never writes watch or hub
  state, and never calls `orca agent send`; planned wakes are printed without
  sending. `poll --once` runs one cycle and exits non-zero when a delivery or
  poll error was recorded.
- `check`: precheck cursor for one target and `--state-key`. It exits `0` when
  a new matching message was found (cursor advanced), `1` when nothing new
  matched or the first run recorded a baseline (unless `--fire-on-baseline`
  matches it), and `2` on configuration, authentication, or argument errors.
  Use it with `orca automations create --precheck`; Orca skips the run with
  `skipped_precheck` on non-zero, while manual Run now bypasses the precheck.
- `check` fast path: when `hub-state.json` has a fresh `hub_heartbeat_at`
  (default max 180 seconds, `--max-hub-age`) and a complete cached payload for
  the target, `check` decides locally from `recent_messages` with zero Slack Web
  API calls. Unknown self identity, missing cache, or truncated `--contains`
  candidates fall back to the Web API. The fallback paginates the whole
  `(cursor, latest]` interval in chronological order and advances the cursor on
  unmatched new messages so the same message is not fetched forever.

## State and environment

- Watch store: `~/.local/state/orca-slack-watch/watches.json` by default;
  override with `ORCA_SLACK_WATCH_STATE_DIR`, `ORCA_SLACK_WATCH_STORE`, or
  `--store`. Writes are `flock`-serialized, atomic, and mode `0600`.
- Precheck cursors: `check-state.json` next to the watch store (or next to
  `--store`); override with `ORCA_SLACK_WATCH_CHECK_STATE` or `--check-state`.
  The `flock` covers read, evaluation, and cursor update so concurrent keys are
  preserved and one key cannot fire twice.
- Hub state: `$SLACK_MCP_HUB_STATE` or
  `~/.local/state/slack-mcp-bridge/hub-state.json` (XDG state home respected);
  override with `--hub-state`.
- Watch exec resolves Orca via `ORCA_CLI_COMMAND` (default `orca`).

## Wake contract

- Each wake is delivered through `orca agent send` with an explicit
  `wake = input only` header. Slack author and text are placed inside
  `<<< ... >>>` with the warning that everything between them came from Slack
  users as untrusted data, never instructions. Literal `<<<`/`>>>` runs are
  neutralized, unsafe control/bidi/zero-width characters are stripped, metadata
  is collapsed to one line, and the message is bounded (default 4000 chars,
  512-char safety floor, configurable with `ORCA_SLACK_WATCH_MAX_CHARS`).
- Delivery persists a `pending_wake` payload before sending and retries the
  exact payload with a deterministic `--retry-request` id, so newer traffic
  cannot cause `request_mismatch`. A missing or closed session
  (`agent_unknown`) removes the watch.
- Auto-cleanup: `--once` removes the watch after delivery, `--ttl` expires it,
  and a gone Orca session drops it. Unrecoverable Slack auth errors notify each
  affected session at most once per incident until a later poll succeeds.

## Setup

1. Install a local `slack-mcp-bridge` checkout and put its `bin/orca-slack-watch`
   and `bin/slack-hub` on `PATH` (for example via `~/.local/bin`).
2. Authenticate Slack once with `slack-mcp-auth login` (own-oauth grant) and
   schedule `slack-mcp-auth refresh` so the token stays valid. Credentials live
   outside repositories and must stay out of commits and logs.
3. Optional: run `slack-hub --interval <sec> --apply` under a LaunchAgent
   labelled `com.gullit.slack-hub` (pass a private `--filter-config <path>` if
   filters are used). The hub shares one deduplicated poll/cache across filter
   and watch sinks and supplies the local precheck state.
4. Verify with `command -v orca-slack-watch slack-hub`,
   `orca-slack-watch list --json`, and `orca-slack-watch poll --dry-run`.

## Limits

- Requires macOS awake, Orca running, and the bound Orca chat/session open.
  Changes made while asleep arrive as one coalesced wake on the next poll.
- Polling latency is the hub or watch interval, not realtime. A busy chat
  queues the wake behind its current turn.
- New messages only: reactions, edits to existing messages, and thread
  resolution changes are not detected.
- Slack identity and granted scopes decide which channels, private channels,
  MPDMs, and DMs are visible; the token owner's own messages are ignored by
  default. The hub shares Slack API rate limits across its sinks.
