# Per-Agent Browsing (teams of subagents)

The base DSH-in-Chrome setup gives **every** agent one shared browser connection.
That is fine for a single user, but it breaks when you spawn a **team of
subagents** who each need to browse at the same time — they all share one
serverName, one Playwright connection, and one tab group, so they contend and
interfere.

This repo ships a **true per-agent browsing** mode: **every** agent gets its
**own** lazy Playwright connection, its **own** serverName, and its **own** tab
group. Teammates browse independently in parallel — and because provisioning is
**universal**, browser capability follows the agent regardless of which persona
it sits on. Switching presets never forfeits it.

## Why the naive approach is shared

DSH mounts an agent preset **once per process** under a standing scope. Every
agent — parent and subagent — merely *joins* that one mount. So a Playwright
row inside the preset is instantiated once and shared by everyone. The
`!!js Date.now()+random` serverName trick does **not** give per-agent isolation;
it runs once at mount time.

## The fix

Provision the browser connection **per agent** from the host side instead of
putting it in the preset:

1. **mcp-client gains a `perAgent` mode.** When enabled, it gives EVERY agent
   its own lazy connection with its own serverName. Tools register into that
   agent's scope only.
2. **A host row** enables that mode.
3. **Deferred discovery** (`deferDiscovery: true`) means no subprocess spawns
   until an agent first uses a browser tool — it calls a `__browser_wake` tool
   once to load them.

## Files

- `per-agent.cordis.patch.yml` — the host-row config (merge into your web
  profile patch). Uses a placeholder token read from the environment.
- `patches/mcp-client-per-agent.patch` — the mcp-client source change that adds
  `perAgent` mode (plus the underlying lazy-connection support it depends on).

## Prerequisites

⚠️ **This is an advanced, build-from-source path.** The bundled patch targets a
specific harness baseline and may need adaptation on newer versions:

- Generated against **DeepSeek Harness `0.1.0-rc.5`** at commit
  `47f943859b` (`47f943859bef60e4160492346772ded9b24f765a`).
- Requires a working Node/pnpm toolchain to rebuild the host libraries.
- Until the `perAgent` mode lands upstream (see [`CONTRIBUTING.md`](./CONTRIBUTING.md)),
  this is the only way to get per-agent browsing.

## Setup

1. **Apply the mcp-client patch** to your DeepSeek Harness checkout:

   ```bash
   cd <your-deepseek-harness-checkout>
   git apply /path/to/patches/mcp-client-per-agent.patch
   ```

   Then rebuild the host libraries (`pnpm run build:lib:host`).

2. **Merge `per-agent.cordis.patch.yml`** into `~/.dsh/profiles/web/cordis.patch.yml`.

3. **Set the token in your environment** (e.g. a local `~/.dsh/secrets.sh`
   sourced by your launcher):

   ```bash
   export PLAYWRIGHT_MCP_EXTENSION_TOKEN='<paste-your-token>'
   ```

   Never hardcode it in a committed file.

4. **Restart the harness.**

## Behavior

- **Every** agent gets its own connection and tab group, regardless of persona.
- Connections are lazy: they connect on first browser use and disconnect after
  an idle window, so idle sessions hold no resident subprocess.
- Discovery is deferred: an agent starts with only a `mcp__*__browser_wake`
  tool. Calling it once connects and registers the `mcp__pw*__browser_*` tools.
  Agents that never browse spawn nothing.
- **Tab hygiene (deterministic):** when a **subagent** finishes, its browser
  connection is torn down and the tabs it explicitly opened are closed
  automatically. Ownership is tracked per agent: only tabs that appeared right
  after that agent's own `browser_tabs` "new" call are closed — never the
  user's personal tabs. Main agents may keep their tabs open. This no longer
  depends on the model remembering to close tabs. (Popup tabs are not tracked
  and may remain; this is the deliberate safety/conservatism tradeoff.)

## Security

⚠️ **Never commit a real `PLAYWRIGHT_MCP_EXTENSION_TOKEN`.** Anyone holding it
can connect to your browser. Keep it in an untracked local file or environment
variable.
