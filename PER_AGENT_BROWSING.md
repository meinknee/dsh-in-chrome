# Per-Agent Browsing (teams of subagents)

The base DSH-in-Chrome setup gives **every** agent one shared browser connection.
That is fine for a single user, but it breaks when you spawn a **team of
subagents** who each need to browse at the same time — they all share one
serverName, one Playwright connection, and one tab group, so they contend and
interfere.

Per-agent browsing gives **every** agent its **own** lazy Playwright connection,
its **own** serverName, and its **own** tab group. Teammates browse
independently in parallel — and because provisioning is **universal**, browser
capability follows the agent regardless of which persona it sits on. Switching
presets never forfeits it.

This mode is **built into recent DeepSeek Harness** (the `perAgent`, `lazy`, and
`deferDiscovery` modes of `mcp-client` landed upstream on `main`). Enabling it
is a pure config change — no source patch, no rebuild.

## Enable it

1. **Merge `per-agent.cordis.patch.yml`** into `~/.dsh/profiles/web/cordis.patch.yml`.
2. **Set the token in your environment** (e.g. a local `~/.dsh/secrets.sh`
   sourced by your launcher):

   ```bash
   export PLAYWRIGHT_MCP_EXTENSION_TOKEN='<paste-your-token>'
   ```

   Never hardcode it in a committed file.
3. **Restart the harness.**

> Requires a DeepSeek Harness build that includes the per-agent mode (landed on
> `main` after `0.1.0-rc.5`). Older releases predate it.

## How it behaves

- **Every** agent gets its own connection and tab group, regardless of persona.
- **Lazy:** connections connect on first browser use and disconnect after an
  idle window, so idle sessions hold no resident subprocess.
- **Deferred discovery:** an agent starts with only a `mcp__*__browser_wake`
  tool. Calling it once connects and registers the `mcp__pw*__browser_*` tools.
  Agents that never browse spawn nothing.
- **Deterministic tab hygiene:** when a **subagent** finishes, its browser
  connection is torn down and the tabs it explicitly opened are closed
  automatically. Ownership is tracked per agent: only tabs that appeared right
  after that agent's own `browser_tabs` "new" call are closed — never the
  user's personal tabs. Main agents may keep their tabs open. This no longer
  depends on the model remembering to close tabs. (Popup tabs are not tracked
  and may remain; this is the deliberate safety/conservatism tradeoff.)
- **Self-healing:** a Chrome-level sweeper reclaims orphaned `connect.html`
  pages whose relay port is dead, so even a crashed agent can't strand a tab.

## Security

⚠️ **Never commit a real `PLAYWRIGHT_MCP_EXTENSION_TOKEN`.** Anyone holding it
can connect to your browser. Keep it in an untracked local file or environment
variable.
