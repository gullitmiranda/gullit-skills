---
name: 1password
description: >-
  Retrieve secrets for agents with the 1Password CLI (`op`) using batched,
  non-interactive access without exposing values in transcripts. Use when a
  task needs `op`, 1Password vaults or items, service accounts, or secret
  injection into a process or file.
---

# 1Password CLI for Agents

Use `op` only to move secrets from 1Password into the process or file that
needs them. Aim for one non-interactive `op` call per task and zero secret
material in the transcript.

## Hard Rules

- Never print, log, echo, or paste secrets into chat, PRs, issues, commits,
  shell history, argv, or world-readable files. Do not use `--reveal`,
  `--no-masking`, or `printenv` on secret variables.
- Never paste service-account tokens, session tokens, or 1Password credentials
  into messages or files; keep them in the process environment or OS keychain.
- Never use `op` to create, share, or grant vault/item access when account
  policy or permissions block it; report the blocker to the owner instead.
- Do not loop `op` per item, secret, or field. Do not call `op item list`
  repeatedly. Resolve item/vault IDs once, reuse them, and avoid name lookups.
- Prefer `op run` or `op inject` so secrets go directly to the consumer. Avoid
  `op read` into shell variables followed by re-expansion in the agent shell.
- When multiple accounts exist, select one explicitly with `--account` or
  `OP_ACCOUNT`; keep account identifiers out of published output.

## Batching

Choose the narrowest single-invocation pattern:

- **Process environment:** map every needed secret as
  `op://<vault>/<item>/<field>` in an env file, then run
  `op run --env-file=<file> -- <command>`. Secrets exist only in the child
  process environment for the command's lifetime.
- **Config file:** render one template with
  `op inject -i <template> -o <target>`. The output mode defaults to `0600`.
  If the consumer requires stdout, redirect to a `chmod 600` temp file, never
  to the transcript. Delete resolved files when done.
- **Item metadata:** fetch all needed fields in one call, for example
  `op item get <item-id> --vault <vault-id> --fields label=<field1>,label=<field2> --format=json`.
  Prefer item and vault IDs over names to cut requests and ambiguity. Use this
  for IDs, field labels, and secret references, not to print concealed values
  into context; resolve values through `op run` or `op inject`.

If a command legitimately needs a value in argv, resolve it inside a process
wrapper (for example `op run -- sh -c '...'`) rather than in the agent's own
shell. Treat `op run` masking as a safety net, not a guarantee.

## Authentication

Desktop app integration is built for interactive terminals: authorization is
per account, tied to a terminal session (macOS/Linux: TTY plus start time),
expires after 10 minutes idle with a 12-hour hard limit, and is revoked when
the app locks. Each new terminal/PTY, locked app, or expired session triggers a
fresh Touch ID/biometric prompt. CLI caching stores item and vault data, not
that authorization.

Options for agents, in preference order:

1. **Service account token (recommended):** create a service account scoped to
   only the required vaults with read-only permissions, store its token in the
   OS keychain, and expose it to the agent process as
   `OP_SERVICE_ACCOUNT_TOKEN` (never in shell profiles, repos, or logs).
   Service accounts are not tied to a person and avoid biometric prompts. Pass
   `--vault` when the account can access more than one vault.
2. **Cached or persistent session (when viable):** keep commands inside one
   persistent terminal with desktop app integration still within its 10-minute
   idle window, or use a manual sign-in session token (`OP_SESSION`, 30-minute
   idle expiry). Manual sessions are weaker and do not fit per-command PTYs.
3. **MCP-capable hosts:** the official
   [1Password Environments MCP Server](https://www.1password.dev/environments/mcp-server)
   manages Environments and mounted `.env` files without returning secret
   values to the agent. Verify its current auth model: it runs in the desktop
   app and uses per-Environment authorization prompts, not a service-account
   token. For unattended MCP servers, wrap the server command with `op run`
   authenticated by a service account so secrets are injected into the process.

Setup steps that depend on the owner (creating and scoping the service
account, storing the token, exposing it to agents or MCP, or enabling the MCP
server) are never performed unilaterally by an agent.

## Common Mistakes

- Multiple `op` calls for different fields or items -> one `inject`, `run`, or
  `item get --fields ...`.
- `op item list` in a loop or repeated name lookups -> resolve IDs once.
- `--reveal`, `--no-masking`, or printing `op read` output -> secrets in
  transcript; use direct injection instead.
- Secret in command arguments or exported in the agent shell -> argv, history,
  or child-process leak; use `op run` or `op inject`.
- Asking `op` to share or grant access against policy -> stop and escalate to
  the owner.
- Assuming auth is cached when `op` prompts for Touch ID -> check the auth mode
  first; never retry prompts in a loop.

References: [app integration security](https://www.1password.dev/cli/app-integration-security),
[service accounts](https://www.1password.dev/service-accounts/),
[environment variables](https://www.1password.dev/cli/secrets-environment-variables),
[config files](https://www.1password.dev/cli/secrets-config-files), and
[1Password Environments MCP Server](https://www.1password.dev/environments/mcp-server).
