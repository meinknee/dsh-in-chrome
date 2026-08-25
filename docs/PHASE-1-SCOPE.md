# Phase 1 Scope — `browserMode` configuration knob

Status: **Scoping (not yet implemented)**
Owner: DSH-in-Chrome
Depends on: nothing (lands on the existing per-agent feature)

## 1. Objective

Introduce a single, validated configuration field — `browserMode` — on the
mcp-client plugin that selects the browser session model. The default value
(`isolated`) reproduces today's behavior byte-for-byte, so existing
deployments are unaffected. The alternate value (`shared`) is reserved for
Phase 2; in Phase 1 it degrades gracefully with a clear, actionable warning
rather than failing hard.

This is a **pure additive change**: it adds a knob and documentation, and
changes no runtime behavior for anyone who does not set `browserMode`.

## 2. Goals

- G1. Add `browserMode: 'isolated' | 'shared'` to the mcp-client config schema
  (both `stdio` and `streamable-http` variants), defaulting to `'isolated'`.
- G2. Reject unknown values at load time via the existing zod/Schemastery
  validation, with a clear error message.
- G3. Keep `isolated` behavior identical to today (no regression).
- G4. Make `shared` degrade safely in Phase 1: log a prominent warning and
  fall back to `isolated` behavior, so configs written ahead of Phase 2 do not
  break Phase 1 installs.
- G5. Document both modes and the decision framework so users can choose
  correctly (see `BROWSER-MODES.md`).

## 3. Non-goals

- NG1. **No shared-session implementation.** `shared` is a reserved value in
  Phase 1; the actual shared-session server is Phase 2.
- NG2. No change to existing `perAgent`, `lazy`, `deferDiscovery`,
  `autoCloseTabsOnDispose`, or `maxConcurrentBrowsers` semantics.
- NG3. No change to the transport layer, tool bridge, or tab-hygiene code.
- NG4. No new dependencies.

## 4. Requirements

### 4.1 Config schema

Add to both union members of `Config` in
`packages/mcp/mcp-client/src/index.ts`:

```ts
browserMode: z.enum(['isolated', 'shared']).default('isolated')
```

Corresponding interface field on `StdioConfig` and `StreamableHttpConfig`:

```ts
/** Browser session model: isolated per-agent contexts (default) or shared real-profile session (Phase 2). */
browserMode?: 'isolated' | 'shared'
```

### 4.2 Resolution semantics

Introduce a small resolver (mirroring how `resolveReconnectPolicy` works) that
maps the raw config into a concrete provisioning strategy:

```ts
type BrowserMode = 'isolated' | 'shared'
function resolveBrowserMode(config): { mode: BrowserMode; degraded: boolean }
```

Rules:

| Input | Output |
|-------|--------|
| `browserMode` omitted | `isolated`, not degraded |
| `browserMode: 'isolated'` | `isolated`, not degraded |
| `browserMode: 'shared'` | `shared`, **degraded** (Phase 1) — warn + fall back to isolated |
| any other value | rejected by zod at load |

Degradation behavior for `shared` in Phase 1:

- Emit a one-time warning via `ctx.logger.warn`:
  `mcp-client(<serverName>): browserMode "shared" is not yet implemented (Phase 2); falling back to "isolated".`
- Continue with the isolated provisioning path.

Rationale for warn-and-fallback over hard-error: forward compatibility. A user
who writes `browserMode: shared` today should get a working (isolated) system
plus a clear signal, not a broken boot. Phase 2 flips this to a real
implementation.

### 4.3 Interaction with `perAgent`

Document and enforce the matrix:

| `browserMode` | `perAgent` | Phase 1 behavior |
|---------------|------------|------------------|
| `isolated` | `true` | per-agent provisioning (`provisionPerAgent`) — unchanged |
| `isolated` | `false`/omitted | single shared connection (`startConnection`/`startLazyConnection`) — unchanged |
| `shared` | any | warn + fall back to isolated (Phase 1) |

Phase 2 will redefine the `shared` × `perAgent` matrix (see Phase 2 scope).

### 4.4 Documentation

- New `docs/BROWSER-MODES.md` (decision framework + trade-off table).
- Update `README.md` and `PER_AGENT_BROWSING.md` to mention `browserMode`.
- Update sample configs (`cordis.patch.yml`, `per-agent.cordis.patch.yml`) with
  commented `browserMode` lines.

## 5. Interface changes

Public surface delta:

- New config field: `browserMode?: 'isolated' | 'shared'`.
- New internal resolver: `resolveBrowserMode(config)`.
- No new exported types beyond the config field.

Backward compatibility: guaranteed. Omitted field ⇒ default `isolated`.

## 6. Behavioral specification

1. On plugin load, zod validates `browserMode`. Invalid value ⇒ activation
   rejected with an actionable message listing valid values.
2. `apply()` calls `resolveBrowserMode(config)`.
3. If degraded (`shared` in Phase 1): log warning, proceed as isolated.
4. Otherwise proceed exactly as today.

## 7. Edge cases

- EC1. `browserMode: shared` + no `perAgent`: warn + fall back to isolated
  single-connection path.
- EC2. Case sensitivity: zod enum is exact-match; `Shared`/`SHARED` rejected.
- EC3. Whitespace/empty string: rejected by zod.
- EC4. Future-proofing: adding a third mode later is a one-line enum extension.

## 8. Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Regression in isolated path | Low | Medium | Unit test asserting isolated behavior unchanged; run existing suite |
| Users confused by accepted-but-degraded `shared` | Medium | Low | Prominent warning + docs stating Phase 2 status |
| Enum drift between schema and interfaces | Low | Low | Single source of truth; type-check catches mismatches |

## 9. Effort estimate

Small. Estimated **0.5 – 1 day** including tests and docs.

Deliverables:
- Schema + interface + resolver change in `index.ts`.
- Unit tests for resolution matrix and validation.
- Docs (`BROWSER-MODES.md`, README, PER_AGENT_BROWSING, sample configs).
- Patch regeneration + dsh-in-chrome commit + upstream PR branch update.

## 10. Acceptance criteria

- AC1. Existing configs (no `browserMode`) behave identically to today.
- AC2. `browserMode: isolated` behaves identically to today.
- AC3. `browserMode: shared` logs the Phase-2 warning and runs isolated.
- AC4. An invalid value (e.g. `browserMode: banana`) is rejected at load with a
  clear message.
- AC5. Docs describe both modes and how to choose.
- AC6. Patch applies cleanly to upstream baseline and builds.

## 11. Rollout

1. Implement in local checkout; unit-test.
2. Rebuild (`pnpm run build:lib:host`).
3. Restart via the watchdog loop; smoke-test isolated mode unchanged.
4. Regenerate `patches/mcp-client-per-agent.patch`.
5. Commit + push dsh-in-chrome; update upstream PR branch.
