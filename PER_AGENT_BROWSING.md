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

This mode is **not yet in released DeepSeek Harness**. The `perAgent`, `lazy`,
and `deferDiscovery` modes of `mcp-client` are implemented and tested, but they
have not merged upstream yet. Until they do, this repo carries the change as a
patch ([`patches/mcp-client-per-agent.patch`](./patches/mcp-client-per-agent.patch))
so early adopters can use it today. We are working to land it upstream; once it
merges, this becomes a pure config change.

## Enable it

> ⚠️ **Build-from-source path.** Requires a working Node/pnpm toolchain to
> rebuild the DeepSeek Harness host libraries.

1. **Apply the patch** to a DeepSeek Harness checkout pinned to the matching
   baseline:

   ```bash
   cd <your-deepseek-harness-checkout>
   git checkout b150a551   # the baseline this patch targets
   git apply /path/to/patches/mcp-client-per-agent.patch
   pnpm run build:lib:host
   ```

2. **Merge `per-agent.cordis.patch.yml`** into `~/.dsh/profiles/web/cordis.patch.yml`.
3. **Set the token in your environment** (e.g. a local `~/.dsh/secrets.sh`
   sourced by your launcher):

   ```bash
   export PLAYWRIGHT_MCP_EXTENSION_TOKEN='<paste-your-token>'
   ```

   Never hardcode it in a committed file.
4. **Restart the harness.**

> The patch targets DeepSeek Harness baseline `b150a551`. Newer upstream commits
> may need light adaptation; the patch is regenerated whenever the feature is
> refreshed.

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
