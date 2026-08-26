# Phase 2 Scope — Shared-session browsing (`browserMode: shared`)

Status: **Revised after M1 spike + Claude-in-Chrome reverse-engineering**
Owner: DSH-in-Chrome
Depends on: Phase 1 (`browserMode` knob)

## 1. Objective

Make `browserMode: shared` real: agents operate in a browser context that is
**logged in as the user**, so they can act on the user's behalf (CRM, bookings,
purchases) without re-authenticating.

## 2. What M1 + reverse-engineering settled

### 2.1 The dead end (confirmed)

Stock `@playwright/mcp` in **extension mode** forcibly isolates every connection
from the user's real profile: it cannot see the user's tabs, cannot read their
cookies, and exposes no cookie/storage tools. Attaching to the user's *running*
Chrome through the extension therefore cannot yield a shared session.

Additionally, the user's running Chrome has **no `--remote-debugging-port`**, so
there is no direct CDP endpoint to it either.

### 2.2 The reference pattern (Claude-in-Chrome, reversed)

We unpacked Anthropic's official **Claude extension v1.0.85** and analyzed its
service worker / control modules:

- It holds the **`debugger`** permission and drives real tabs via
  `chrome.debugger.attach({tabId})` + `chrome.debugger.sendCommand`.
- It opens pages with `chrome.tabs.create` and injects with `chrome.scripting`.
- It creates **no isolated contexts**.

Conclusion: Anthropic's model is *control the real context via CDP*, not
isolate. Operating in the real context is precisely what makes sessions
inherit for free.

### 2.3 The winning combination (proven)

Combine the user's dedicated-instance idea with that pattern:

- Launch a **dedicated Chrome instance** with `--remote-debugging-port=9222`
  and its **own profile** (the user's main Chrome is never touched).
- Point **stock `@playwright/mcp --cdp-endpoint http://127.0.0.1:9222`** at it.

Verified empirically: with `--cdp-endpoint`, `browser_tabs` lists the **real
tabs of that instance's default context** (not an isolated context). Cookies
and storage are shared within that context, so agents are logged in wherever
that instance is logged in.

**Result: no custom browser server is required.** Stock `@playwright/mcp`
already speaks MCP and operates in the default context when pointed at a CDP
endpoint. The remaining work is managing the dedicated Chrome and seeding its
session.

## 3. Goals

- G1. Agents in `shared` mode arrive logged in on target sites.
- G2. Cleanup closes **only agent-opened tabs**, never pre-existing tabs.
- G3. Core browsing toolset parity with `isolated` mode (stock toolset already
  satisfies this).
- G4. Speaks MCP so mcp-client integrates unchanged.
- G5. Honors the concurrency cap and lazy/defer-discovery semantics.
- G6. Manages the dedicated Chrome lifecycle (start, health, restart, stop).
- G7. Seeds the dedicated instance with the user's sessions (see §6).

## 4. Non-goals

- NG1. No change to `isolated` mode (Phase 1 default stays as-is).
- NG2. No multi-user tenancy; single-user (operator's profile).
- NG3. No control of the user's *main* running Chrome (deliberately avoided —
  dedicated instance only).
- NG4. No perfect anti-bot evasion; sites that detect automation may challenge.

## 5. Architecture

```
mcp-client (browserMode: shared)
   └─ ensures dedicated Chrome is up ─► chrome-manager
   │                                       └─ launch: chrome --remote-debugging-port=9222 \
   │                                          --user-data-dir=<agent-profile> ...
   └─ spawns ─► @playwright/mcp --cdp-endpoint http://127.0.0.1:9222
                   └─ operates in the instance's DEFAULT context (shared session)
                       └─ per-agent tab ownership ledger (cleanup)
```

Components:

1. **Chrome manager** — ensure a dedicated Chrome is running on
   `--remote-debugging-port` with its own profile; health-check `/json/version`;
   restart on crash; stop on shutdown.
2. **CDP endpoint** — `http://127.0.0.1:<port>` handed to stock `@playwright/mcp`
   via `--cdp-endpoint`.
3. **Shared context** — stock server routes all page ops to the instance's
   default context; sessions inherited from that profile.
4. **Ownership ledger** — record every tab an agent opens (URL + timestamp +
   agent id); feed cleanup.
5. **Cleanup engine** — on agent dispose, close only ledger-owned tabs; never
   close pre-existing tabs.
6. **Session seeder** — populate the dedicated profile with the user's logins
   (§6).

## 6. Session seeding (the one open sub-problem)

The dedicated instance starts with an empty profile, so it must be populated
before agents can act as the user. Candidate strategies:

- **S1 — One-time manual login.** User signs in once in the dedicated browser;
  it persists in its profile. Simple, reliable, survives 2FA/CAPTCHA manually.
  Cost: one manual sign-in per site.
- **S2 — Cookie copy from main profile.** Copy cookies (+ encryption key /
  Local State) from the user's main Chrome profile into the dedicated profile.
  Zero manual steps, but fragile across Chrome versions and touches sensitive
  credential material.
- **S3 — Storage-state seed.** Export `storageState` from a logged-in session
  and replay via CDP `Network.setCookies`. Works for cookie-auth sites; misses
  localStorage-dependent sessions.

Recommendation: ship **S1** as the default (reliable, low-risk) and keep **S2**
as an opt-in convenience behind a documented caveat.

## 7. Detailed design decisions

### 7.1 Dedicated Chrome lifecycle

- Fixed port range (e.g. `9222`) or allocated port; fixed profile dir under
  `~/.dsh/agent-browser/`.
- Launch flags: `--remote-debugging-port`, `--user-data-dir`,
  `--profile-directory=Default`, `--no-first-run`, `--no-default-browser-check`.
- Health check via `GET /json/version`; auto-relaunch on failure; refuse to run
  if the port is taken by an unexpected process.

### 7.2 Toolset parity

Provided by stock `@playwright/mcp` unchanged — no adaptation needed beyond
confirming snapshot format matches what agents already parse.

### 7.3 Ownership-ledger cleanup

Same design as before: record on open, close only ledger-owned tabs on dispose,
using whose-clause closes to avoid index races on the shared tab strip.

### 7.4 Concurrency

Reuse the global cap (`maxConcurrentBrowsers`, default 3). All agents share one
instance/context; cap limits simultaneous active sessions.

### 7.5 Lazy / defer-discovery

Preserve lazy connect + defer-discovery: no subprocess until first browser use;
idle disconnect; reconnect on demand.

### 7.6 Security

Document prominently that `shared` mode exposes the user's real session to
agents — that is the point of the mode.

## 8. Edge cases

- EC1. Dedicated Chrome crashed / not running → manager relaunches; clear error
  during outage.
- EC2. Port collision with an unexpected process → detect and abort with a clear
  message rather than hijacking.
- EC3. Multiple agents sharing one context → ownership ledger + whose-clause
  closes prevent cross-agent deletion.
- EC4. Site detects automation → may challenge; document limitations.
- EC5. Force-kill strands tabs → reuse stale-page sweep concepts.
- EC6. User logs out mid-task → agents see logged-out state (expected).

## 9. Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Seeding fragility (S2) | Medium | Medium | Ship S1 default; gate S2 behind opt-in |
| Dedicated Chrome drifts from user's live logins | Medium | Low | Refresh via reseed / manual login |
| Shared-context interference between agents | Medium | Medium | Ownership ledger + whose-clause closes |
| Anti-bot challenges on target sites | High | Medium | Document; keep programmatic-login escape hatch |
| Snapshot format mismatch vs isolated | Low | High | Golden tests comparing isolated vs shared |

## 10. Milestones

- **M1 — Done:** CDP-attach proof; confirmed `--cdp-endpoint` operates in the
  default context; Claude-in-Chrome pattern studied.
- **M2 — Chrome manager:** launch/health/restart of dedicated instance; wiring
  into mcp-client `shared` mode.
- **M3 — Seeding:** implement chosen strategy (S1 default, S2 opt-in).
- **M4 — Ownership + cleanup:** ledger + dispose-time close of agent tabs only.
- **M5 — Hardening:** edge cases, crash recovery, docs, patch + PR.

## 11. Effort estimate

Much smaller than the original vendoring plan (no custom server). Roughly
**1 – 2 weeks** across M2–M5, dominated by lifecycle management and seeding
robustness rather than tool reimplementation.

## 12. Acceptance criteria

- AC1. In `shared` mode, an agent navigating to a site where the dedicated
  instance is logged in arrives logged in.
- AC2. Dispose closes only agent-opened tabs; pre-existing tabs untouched.
- AC3. Core browsing tasks succeed equivalently to `isolated` mode.
- AC4. Concurrency cap honored; lazy/defer semantics preserved.
- AC5. Dedicated Chrome crash triggers auto-relaunch, not a hang.
- AC6. Patch applies cleanly to upstream baseline and builds.

## 13. Rollout

1. M2 Chrome manager + flip `browserMode: shared` from degraded to functional.
2. M3 seeding (S1 first).
3. M4 ownership + cleanup.
4. M5 hardening; regenerate patch; commit + push dsh-in-chrome; update upstream
   PR branch.
5. Update docs (`BROWSER-MODES.md`) marking `shared` as GA.
