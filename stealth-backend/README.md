# Stealth Backend (Tier 2)

An optional, separate-process browser backend that defeats bot-detection walls
(Cloudflare, Queue-It, login walls) which a plain Playwright-controlled Chrome
trips over. It is the Tier 2 companion to the Tier 1 dedicated-Chrome work.

## What it is

`stealth_bridge.py` launches an **undetected Chrome** via
[nodriver](https://github.com/ultrafunkamsterdam/nodriver) and exposes it on a
CDP port. Downstream, `@playwright/mcp --cdp-endpoint` (or any CDP client)
attaches to that port exactly as it does to the Tier 1 dedicated Chrome — so
the rest of the pipeline is unchanged. Playwright remains the default backend;
this is an opt-in alternative for when an agent hits a wall.

Because nodriver steers a real Chrome with stealth patches (masking
`navigator.webdriver`, patching automation traces), sites that challenge a
stock automation driver usually let this one through.

## License boundary (why a separate process)

`nodriver` is licensed **AGPL-3.0**. This project is **MIT**. To keep the two
licenses cleanly apart:

- nodriver lives **only** in this directory's own virtualenv (`.venv/`).
- The MIT codebase never imports or embeds nodriver. It spawns
  `stealth_bridge.py` as an **external program** and talks to the resulting
  Chrome over CDP — the standard "external program" boundary.
- `.venv/` is gitignored; `requirements.txt` declares the pinned dependency so
  anyone can rebuild the venv.

## Setup

Requires Python 3.10+ (nodriver uses modern type syntax):

```bash
cd stealth-backend
python3.12 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
```

## Usage

```bash
./.venv/bin/python stealth_bridge.py \
    --port 7444 \
    --user-data-dir /tmp/stealth-profile \
    [--user-agent "Mozilla/5.0 ..."] \
    [--timezone America/New_York]
```

The bridge prints `READY port=<N>` to stdout once Chrome is accepting CDP
connections, then blocks until terminated (SIGINT/SIGTERM shuts Chrome down).
`<N>` is the **actual** port Chrome bound — nodriver may assign a different one
than requested, so always read it from the `READY` line.

Then attach Playwright MCP:

```bash
npx @playwright/mcp@latest --cdp-endpoint=http://127.0.0.1:<N>
```

## Notes

- Cold-start can take a few seconds; the bridge announces readiness only after
  Chrome is up.
- The bridge keeps Chrome alive until it is killed. Terminate it (or send
  SIGTERM) when the agent is done so the profile locks are released.
