# DSH in Chrome

**Real browser use for [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) — agents drive your existing Chrome session.**

A small composition that gives any agent in DeepSeek Harness full browser tools — navigate, click, type, press keys, fill forms, scroll, extract, screenshot — that operate on your **existing running Chrome**, not a separate window. Tabs open in your current session inside their own tab group, and your logged-in sessions are reused.

## What it feels like

Say to any agent in the harness:

> *"Use the DSH in Chrome extension and access my bookings tab."*

The agent navigates, reads the page (via Playwright's accessibility tree — no vision model needed), clicks, and types — all inside the Chrome you already have open.

## Features

- **Drives your real Chrome** — no separate window, no `--no-sandbox` warning.
- **Reuses your logged-in sessions** — cookies and localStorage carry over.
- **Works solo or in teams** — a single shared browser for everyday use, or per-agent browsing so each subagent gets its own connection and tab group.

## Requirements

- DeepSeek Harness (web profile)
- Chrome (or Edge) running
- The [Playwright Extension](https://chromewebstore.google.com/detail/playwright-extension/mmlmfjhmonkocbjadbfplnigmagldckm) installed

## Install

Pick one of two setups.

### Option A — single shared browser (simplest)

One connection shared by every agent. Fine for a single user.

1. **Copy the patch** into your web profile:

   ```bash
   cp cordis.patch.yml ~/.dsh/profiles/web/cordis.patch.yml
   ```

   (If you already have a `cordis.patch.yml`, merge the entries rather than overwriting.)

2. **Install the Playwright Extension** from the Chrome Web Store:
   https://chromewebstore.google.com/detail/playwright-extension/mmlmfjhmonkocbjadbfplnigmagldckm

3. **Get your token:** click the Playwright Extension icon → status page → copy `PLAYWRIGHT_MCP_EXTENSION_TOKEN`.

4. **Put your token** into `cordis.patch.yml` where indicated (replace the placeholder). This auto-approves connections so you don't get an approval dialog every time.

5. **Restart the harness.**

### Option B — per-agent browsing (teams of subagents)

Every agent gets its **own** connection and tab group, so a team of subagents can browse in parallel without contending on one browser.

> ⚠️ **Experimental.** This mode is **not yet in released DeepSeek Harness**. It requires applying the bundled patch ([`patches/mcp-client-per-agent.patch`](./patches/mcp-client-per-agent.patch)) to a pinned Harness checkout and rebuilding. We are working to merge it upstream; until then it is a build-from-source path. Full steps in **[Per-Agent Browsing](./PER_AGENT_BROWSING.md)**.

1. **Apply the patch + rebuild** your DeepSeek Harness checkout (see [Per-Agent Browsing](./PER_AGENT_BROWSING.md)).
2. **Merge `per-agent.cordis.patch.yml`** into `~/.dsh/profiles/web/cordis.patch.yml`.
3. **Set the token in your environment** (e.g. a local `~/.dsh/secrets.sh` sourced by your launcher):

   ```bash
   export PLAYWRIGHT_MCP_EXTENSION_TOKEN='<paste-your-token>'
   ```

   Never hardcode it in a committed file.
4. **Restart the harness.**

See **[Per-Agent Browsing](./PER_AGENT_BROWSING.md)** for how it behaves.

## Usage

Any agent in the harness now has the tools. Just say:

> *"Use the DSH in Chrome extension and open OwnerRez."*
> *"Use the DSH in Chrome extension and access my calendar tab."*

Available tools include `mcp__playwright__browser_navigate`, `browser_click`, `browser_type`, `browser_press_key`, `browser_fill_form`, `browser_scroll`, `browser_snapshot`, `browser_tabs`, and more.

## Security

⚠️ **Never commit a real `PLAYWRIGHT_MCP_EXTENSION_TOKEN`.** Anyone with that token can connect to your browser. Always use the placeholder and paste your own token locally.

## License

[MIT](./LICENSE)
