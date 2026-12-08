# Pi coding agent: mise-managed install with self-update

Status: current (decision, 2026-12-08)

## Context

`pi` is installed via mise (`"npm:@earendil-works/pi-coding-agent" = "latest"` in
`~/.config/mise/config.toml`). Because a package manager provides the install,
`pi update --self` fails with "pi cannot self-update this installation", which
also broke bb's provider auto-upgrade.

## Decision

- `~/.pi/agent/settings.json` now sets:
  `"selfUpdateCommand": ["mise", "upgrade", "npm:@earendil-works/pi-coding-agent"]`
- Chosen over `PI_SELF_UPDATE_COMMAND` because the setting travels with pi
  itself, so it works in any environment bb or another harness spawns pi in.
- Chosen `mise upgrade` (respects the `latest` range) over the doc's example
  `mise use -g npm:{packageName}@{version}`, which would rewrite the mise
  config from `latest` to a pinned version on every update.
- mise's `minimum_release_age = "24h"` still applies: brand-new pi releases
  land at most 24h late, matching supply-chain-safety preferences.

Validated end-to-end with `pi update --self --force` (exit 0, delegates to
mise).
