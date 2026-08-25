# Phase 2 Scope — Shared-session browser server (`browserMode: shared`)

Status: **Scoping (not yet implemented)**
Owner: DSH-in-Chrome
Depends on: Phase 1 (`browserMode` knob)

## 1. Objective

Make `browserMode: shared` real: agents operate in the user's **actual Chrome
profile** and are seamlessly logged in as the user, so they can act on the
user's behalf (CRM, bookings, purchases) without re-authenticating.

The hard constraint discovered in testing: **stock `@playwright/mcp` in
extension mode forcibly isolates every connection from the user's real profile
— it cannot see the user's tabs, cannot read their cookies, and exposes no
cookie/storage tools.** Therefore `shared` mode requires our own browser
server that talks CDP directly and can attach to the user's default context.

## 2. Goals

- G1. Agents in `shared` mode inherit the user's live session (cookies +
  localStorage) on target sites.
- G2. Cleanup closes **only agent-opened tabs**, never the user's pre-existing
  tabs.
- G3. Core browsing toolset parity with `isolated` mode (navigate, click,
  type, snapshot, tabs, evaluate, etc.).
- G4. Speaks MCP so mcp-client integrates unchanged.
- G5. Honors the concurrency cap and lazy/defer-discovery semantics.
- G6. Degrades safely when Chrome/extension is unreachable.

## 3. Non-goals

- NG1. No change to `isolated` mode (Phase 1 default stays as-is).
- NG2. No multi-user tenancy; this is single-user (the operator's profile).
- NG3. No headless/launched-browser variant in this phase (extension/CDP attach
  only).
- NG4. No perfect anti-bot evasion; sites that detect automation may still
  challenge.

## 4. Strategic approach: vendor + extend, do not reinvent

Reimplementing a browser toolset from scratch is wasteful and error-prone.
**Recommended: vendor `@playwright/mcp` (Apache-2.0) into our own package and
extend it** to support a "shared context" mode:

- Fork/vendor the `@playwright/mcp` source under `packages/` with license
  attribution retained.
- Add a `--shared-context` mode where the server attaches to the user's
  **default/persistent context** (identified via CDP) instead of creating an
  isolated context per connection.
- Add identity-based tab ownership so cleanup can close only agent-opened tabs.

Fallback if vendoring proves impractical: implement a minimal bespoke server
covering only the tools agents actually use (see §7). Vendoring is preferred.

## 5. Architecture

```
mcp-client (browserMode: shared)
   └─ spawns ─► dsh-browser-server (our vendored/extended @playwright/mcp)
                   └─ chromium.connectOverCDP(user's Chrome via extension)
                       ├─ default/persistent context  ← agents operate HERE (shared session)
                       └─ per-agent tab ownership ledger
```

Components:

1. **CDP connector** — connect to the user's running Chrome through the
   Playwright extension endpoint (same token handshake as today).
2. **Context manager** — identify the user's default/persistent context; in
   `shared` mode all agents operate in it.
3. **Tool registry** — the vendored toolset, adapted so page ops target the
   shared context.
4. **Ownership ledger** — record every tab an agent opens (URL + timestamp +
   agent id); feed cleanup.
5. **Cleanup engine** — on agent dispose, close only ledger-owned tabs; never
   close pre-existing user tabs.
6. **MCP server wrapper** — StdioServerTransport so mcp-client consumes it as a
   normal MCP server.

## 6. Detailed design decisions

### 6.1 Attaching to the default context

- Use `chromium.connectOverCDP(endpoint)` where `endpoint` is the extension's
  CDP websocket URL (derived from the same relay/token used today).
- Enumerate `browser.contexts()`; select the persistent/default context (the
  one holding the user's real profile), not a freshly created one.
- In `shared` mode, do **not** create per-agent contexts; route all page ops to
  the default context.

Risk: identifying "the" default context reliably across Chrome versions.
Mitigation: heuristic (persistent context / first non-empty) + config override
(`sharedContextIndex`).

### 6.2 Toolset parity

Minimum tool set agents rely on (match `isolated` availability):

`browser_navigate`, `browser_click`, `browser_type`, `browser_snapshot`,
`browser_tabs`, `browser_evaluate`, `browser_hover`, `browser_press_key`,
`browser_select_option`, `browser_fill_form`, `browser_wait_for`,
`browser_take_screenshot`, `browser_resize`, `browser_close`,
`browser_new_page` (opens a new tab in the shared context), plus
`browser_console_messages`, `browser_network_requests`.

Compatibility requirement: `browser_snapshot` output format must match what
agents already parse in `isolated` mode, so prompts/system prompts work
unchanged.

### 6.3 Ownership-ledger cleanup

- Record on open: `{ agentId, url, tabId, openedAt }`.
- On dispose: close tabs whose `agentId` matches AND that were opened by that
  agent; ignore everything else.
- Use URL-exact / whose-clause closes (reuse the technique proven in
  `chromeSweep.ts`) to avoid index races on the shared tab strip.
- Never close a tab that predates the agent's session.

### 6.4 Concurrency

- Reuse the global cap (`maxConcurrentBrowsers`, default 3).
- In `shared` mode all agents share one context, so "connections" ≈ active
  agent sessions; cap still applies to prevent overwhelming Chrome.

### 6.5 Lazy / defer-discovery

- Preserve lazy connect + defer-discovery semantics: no subprocess until first
  browser use; idle disconnect; reconnect on demand.

### 6.6 Security

- Token handling identical to today (env-supplied, redacted from results).
- The shared context exposes the user's real session to agents — document this
  prominently; it is the point of the mode.

## 7. Bespoke-server fallback (if vendoring fails)

Minimal server implementing only §6.2 tools against the default context via
Playwright directly. Lower fidelity, lower maintenance surface, but still meets
G1/G2/G3 for core flows.

## 8. Edge cases

- EC1. User's Chrome not running / extension not connected → clear error,
  graceful retry.
- EC2. Multiple agents sharing one context concurrently → ownership ledger +
  whose-clause closes prevent cross-agent deletion.
- EC3. Site detects automation → may challenge; document limitations.
- EC4. Profile locked by another instance → detect and report.
- EC5. Crash / force-kill stranding → reuse stale-page sweep concepts.
- EC6. User logs out mid-task → agents see logged-out state (expected).

## 9. Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Identifying default context reliably | Medium | High | Heuristic + config override; test across versions |
| Vendored code drift from upstream | Medium | Medium | Pin version; document upgrade procedure |
| Snapshot format incompatibility | Medium | High | Golden tests comparing isolated vs shared snapshots |
| Shared-context interference between agents | Medium | Medium | Ownership ledger + whose-clause closes |
| Anti-bot challenges on target sites | High | Medium | Document; keep programmatic-login escape hatch |

## 10. Milestones

- **M1 — Proof of concept:** CDP connect + default-context identification +
  navigate + snapshot in shared context.
- **M2 — Toolset parity:** implement/adapt full §6.2 tool set; golden snapshot
  tests.
- **M3 — Ownership + cleanup:** ledger + dispose-time close of agent tabs only.
- **M4 — Integration:** wire into mcp-client `shared` mode; concurrency +
  lazy/defer; config matrix finalized.
- **M5 — Hardening:** edge cases, crash recovery, docs, patch + PR.

## 11. Effort estimate

Large. Estimated **2 – 4 weeks** of focused work across M1–M5 (vendoring path),
more if bespoke fallback is required. M1 is a discrete spike that de-risks the
highest-uncertainty item (§6.1) before committing to the full build.

## 12. Acceptance criteria

- AC1. In `shared` mode, an agent navigating to a site where the user is logged
  in arrives logged in.
- AC2. Dispose closes only agent-opened tabs; user tabs untouched.
- AC3. Core browsing tasks succeed equivalently to `isolated` mode.
- AC4. Concurrency cap honored; lazy/defer semantics preserved.
- AC5. Chrome-unreachable degrades with a clear error, not a hang.
- AC6. Patch applies cleanly to upstream baseline and builds.

## 13. Rollout

1. Spike M1 to retire §6.1 risk.
2. Build M2–M5 incrementally with tests at each milestone.
3. Flip `browserMode: shared` from degraded to functional in mcp-client.
4. Regenerate patch; commit + push dsh-in-chrome; update upstream PR branch.
5. Update docs (`BROWSER-MODES.md`) marking `shared` as GA.
