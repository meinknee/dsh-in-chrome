# Contributing per-agent browsing upstream

The ultimate goal is to make **per-agent browsing** a config-only feature of
DeepSeek Harness — no source patch, no rebuild — by landing the `perAgent` mode
of `mcp-client` in the upstream project.

Until that lands, this repo carries the change as a patch
(`patches/mcp-client-per-agent.patch`) so early adopters can use it today.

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

With those two features in `mcp-client`, enabling per-agent browsing becomes a
pure config change (a host row with `perAgent: true`), which is exactly what
belongs in a released framework.

## Proposed upstream change

Target: `packages/mcp/mcp-client` in
[deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness).

Files touched by the patch:

- `src/lazy.ts` (new) — lazy connection lifecycle (`startLazyConnection`).
- `src/provision.ts` (new) — per-agent provisioning (`provisionPerAgent`).
- `src/index.ts` — `lazy` / `lazyIdleTimeoutMs` / `perAgent` / `preset` config
  fields on both stdio and streamable-http schemas; dispatch to per-agent mode.
- `src/connection.ts` — plumb an `acquire` hook through tool syncing.
- `src/tools.ts` — optional `acquire` so lazy connections can wake on demand.

## Steps to land it

1. Fork `deepseek-ai/deepseek-harness` and rebase the patch onto current
   `main` (the bundled patch targets an older checkout and will need adapting).
2. Split into logical commits: lazy connections first, then per-agent mode.
3. Add tests mirroring the existing `mcp-client` suite (the patch already keeps
   the existing `syncTools` call sites compatible).
4. Open a PR with a clear motivation: per-agent browser isolation for teams of
   subagents, enabled by config alone.
5. Iterate with maintainers on naming/API shape.

## Keeping this repo honest

While the patch is unreleased, `PER_AGENT_BROWSING.md` states plainly that it
targets a specific (older) harness checkout and may need adaptation on current
upstream. Once the feature lands upstream, this repo's per-agent docs become a
thin config recipe and the patch can be retired.
