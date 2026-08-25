# Contributing per-agent browsing upstream

The goal is to make **per-agent browsing** a config-only feature of DeepSeek
Harness — no source patch, no rebuild — by landing the `perAgent`, `lazy`, and
`deferDiscovery` modes of `mcp-client` in the upstream project.

Until that lands, this repo carries the change as a patch
([`patches/mcp-client-per-agent.patch`](./patches/mcp-client-per-agent.patch))
so early adopters can use it today.

## Why it's a patch today

Released DeepSeek Harness `mcp-client` has no notion of provisioning one MCP
connection **per agent**. The patch adds:

- `lazy` connections — discover tools at startup, disconnect after an idle
  window, reconnect on demand (keeps idle sessions from holding a subprocess).
- `deferDiscovery` — skip even the startup discovery: register a single
  `__browser_wake` tool and connect only when an agent first uses a browser
  tool, so agents that never browse spawn nothing.
- `perAgent` mode — give every agent its own connection with its own serverName,
  registered into that agent's scope only, torn down when the agent ends.
- Deterministic tab hygiene + a Chrome-level sweeper so subagent tabs are closed
  on dispose and orphaned connect pages are reclaimed.

With those features in `mcp-client`, enabling per-agent browsing becomes a pure
config change (a host row with `perAgent: true`), which is exactly what belongs
in a released framework.

## Landing it upstream

Target: `packages/mcp/mcp-client` in
[deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness).

Files:

- `src/lazy.ts` (new) — lazy connection lifecycle (`startLazyConnection`).
- `src/provision.ts` (new) — per-agent provisioning (`provisionPerAgent`).
- `src/tabTracker.ts`, `src/diag.ts`, `src/chromeSweep.ts` (new) — per-agent tab
  ownership, file diagnostics, and the Chrome-level stale-page sweeper.
- `src/index.ts` — `lazy` / `lazyIdleTimeoutMs` / `perAgent` / `deferDiscovery` /
  `maxConcurrentBrowsers` config fields; dispatch to per-agent mode.
- `src/connection.ts`, `src/tools.ts` — acquire hook, tab-cap enforcement,
  secret redaction, and result observation for the tab tracker.

Process: split into logical commits (lazy → per-agent → tab hygiene/sweeper),
add tests mirroring the existing `mcp-client` suite, and open a PR with a clear
motivation: per-agent browser isolation for teams of subagents, enabled by
config alone.

## Keeping this repo honest

While the feature is unreleased, `PER_AGENT_BROWSING.md` states plainly that it
targets a specific harness baseline and may need adaptation on current upstream.
Once the feature lands upstream, this repo's per-agent docs become a thin config
recipe and the patch can be retired.
