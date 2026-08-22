# DSH in Chrome

**Browser use for [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) — drive your real Chrome session, Claude-in-Chrome style.**

A small composition that gives any agent in DSH full browser **action** tools (navigate, click, type, press keys, fill forms, scroll, extract, screenshot…) that operate on **your existing running Chrome** — not a separate window. Tabs open in your current session inside their own tab group, and your logged-in sessions are reused.

## What it feels like

Say to any agent in the harness:

> *"Use the DSH in Chrome extension and access my bookings tab."*

The agent navigates, reads the page (via Playwright's accessibility tree — no vision model needed), clicks, and types — all inside the Chrome you already have open.

> 🧑‍🤝‍🧑 **Running a team of subagents?** See **[Per-Agent Browsing](./PER_AGENT_BROWSING.md)** — each teammate gets its own browser connection and tab group so they can browse in parallel without contending.

## How it works

- **Engine:** [Microsoft's `@playwright/mcp`](https://github.com/microsoft/playwright-mcp) — ~30 browser tools driven over Playwright's accessibility tree.
- **Bridge:** DSH's built-in [`@deepseek-ai/dsh-mcp-client`](https://github.com/deepseek-ai/deepseek-harness) registers those tools natively as `mcp__playwright__browser_*`.
- **Mode:** `--extension` connects to your **existing running Chrome** via the [Playwright Extension](https://chromewebstore.google.com/detail/playwright-extension/mmlmfjhmonkocbjadbfplnigmagldckm), so there's no separate window and no `--no-sandbox` warning.

## Requirements

- DeepSeek Harness (web profile)
- Chrome (or Edge) running
- The [Playwright Extension](https://chromewebstore.google.com/detail/playwright-extension/mmlmfjhmonkocbjadbfplnigmagldckm) installed

## Quick install (recommended — drop-in)

1. **Copy the patch** into your web profile:

   ```bash
   cp cordis.patch.yml ~/.dsh/profiles/web/cordis.patch.yml
   ```

   (If you already have a `cordis.patch.yml`, merge the two entries in rather than overwriting.)

2. **Install the Playwright Extension** from the Chrome Web Store:
   https://chromewebstore.google.com/detail/playwright-extension/mmlmfjhmonkocbjadbfplnigmagldckm

3. **Get your token:** click the Playwright Extension icon → status page → copy `PLAYWRIGHT_MCP_EXTENSION_TOKEN`.

4. **Put your token** into `cordis.patch.yml` where indicated (replace the placeholder). This auto-approves connections so you don't get an approval dialog every time.

5. **Restart the harness.**

That's it — every agent in the harness now has the browser tools.

## Advanced: per-agent browsing (teams of subagents)

> 🧑‍🤝‍🧑 **Running a team of subagents who each need to browse at once?** See **[Per-Agent Browsing](./PER_AGENT_BROWSING.md)** — each teammate gets its own browser connection and tab group so they browse in parallel without contending.

⚠️ **This is an advanced path.** Unlike the drop-in install above, it requires **patching and rebuilding the DeepSeek Harness source** (it adds a `perAgent` mode to `mcp-client`). It is aimed at developers comfortable building from source. Full steps are in [`PER_AGENT_BROWSING.md`](./PER_AGENT_BROWSING.md).

## Roadmap: making per-agent browsing a drop-in

Today per-agent browsing needs a source patch because `mcp-client` has no `perAgent` mode in released Harness. The clean fix is to **contribute that mode upstream** to DeepSeek Harness, so a future release supports it via config alone — no patching or rebuilding for anyone. Tracked in [`CONTRIBUTING.md`](./CONTRIBUTING.md).

## Usage

Any agent in the harness now has the tools. Just say:

> *"Use the DSH in Chrome extension and open OwnerRez."*
> *"Use the DSH in Chrome extension and access my calendar tab."*

Available tools include `mcp__playwright__browser_navigate`, `browser_click`, `browser_type`, `browser_press_key`, `browser_fill_form`, `browser_scroll`, `browser_snapshot`, `browser_tabs`, and more.

## Security

⚠️ **Never commit a real `PLAYWRIGHT_MCP_EXTENSION_TOKEN`.** Anyone with that token can connect to your browser. Always use the placeholder and paste your own token locally.

## Credits

Built on [Microsoft Playwright MCP](https://github.com/microsoft/playwright-mcp) and DeepSeek Harness's native MCP client bridge. Inspired by Anthropic's "Claude in Chrome."

## License

[MIT](./LICENSE)
