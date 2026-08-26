#!/usr/bin/env python3
"""
Stealth browser bridge (Tier 2).

Launches an undetected Chrome via `nodriver` and exposes it on a CDP port so
that `@playwright/mcp --cdp-endpoint` (or any CDP client) can attach to it.
Its purpose is to defeat bot-detection walls (Cloudflare, Queue-It, login
walls) that a plain Playwright-controlled Chrome trips over.

Why a separate process:
-----------------------
`nodriver` is licensed AGPL-3.0. This project is MIT. To keep the two licenses
cleanly apart, this bridge runs as its OWN process in its OWN virtualenv; the
MIT codebase never imports or embeds nodriver — it merely spawns this script as
an external program and talks to the resulting Chrome over CDP. That is the
standard "external program" boundary that keeps AGPL code out of the MIT tree.

Usage:
------
    .venv/bin/python stealth_bridge.py \
        --port 7222 \
        --user-data-dir /tmp/stealth-profile \
        [--user-agent "..."] \
        [--timezone America/New_York]

Prints `READY port=<port>` to stdout once Chrome is accepting CDP connections,
then blocks until terminated (SIGINT/SIGTERM cleans up Chrome).
"""

import argparse
import asyncio
import re
import signal
import subprocess
import sys
import time


def find_cdp_port(user_data_dir: str) -> int | None:
    """Scan running Chrome processes for the CDP port bound to this profile."""
    try:
        out = subprocess.check_output(["ps", "aux"], text=True)
    except Exception:
        return None
    for line in out.splitlines():
        if "--remote-debugging-port=" in line and user_data_dir in line:
            match = re.search(r"--remote-debugging-port=(\d+)", line)
            if match:
                return int(match.group(1))
    return None


async def run(args: argparse.Namespace) -> None:
    import nodriver  # imported lazily so --help works without the venv

    extra_args = [
        f"--remote-debugging-port={args.port}",
        "--no-first-run",
        "--no-default-browser-check",
        "--no-service-autorun",
        "--profile-directory=Default",
    ]
    if args.user_agent:
        extra_args.append(f"--user-agent={args.user_agent}")
    if args.timezone:
        extra_args.append(f"--force-time-zone={args.timezone}")

    browser = await nodriver.start(
        user_data_dir=args.user_data_dir,
        headless=False,
        additional_browser_args=extra_args,
    )

    # nodriver can override the requested CDP port, so discover the real one
    # from the launched Chrome's command line before announcing readiness.
    actual_port = args.port
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        found = find_cdp_port(args.user_data_dir)
        if found is not None:
            actual_port = found
            break
        await asyncio.sleep(0.2)

    stop_event = asyncio.Event()

    def _shutdown(_signum, _frame):
        stop_event.set()

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    print(f"READY port={actual_port}", flush=True)
    try:
        await stop_event.wait()
    finally:
        try:
            await browser.stop()
        except Exception:
            pass


def main() -> int:
    parser = argparse.ArgumentParser(description="Undetected Chrome CDP bridge.")
    parser.add_argument("--port", type=int, required=True, help="CDP port to listen on.")
    parser.add_argument("--user-data-dir", required=True, help="Chrome profile directory.")
    parser.add_argument("--user-agent", default=None, help="Override the user agent.")
    parser.add_argument("--timezone", default=None, help="Force the browser timezone.")
    args = parser.parse_args()

    try:
        asyncio.run(run(args))
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
