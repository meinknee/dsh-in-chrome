# Browser session modes

DSH-in-Chrome supports two ways for agents to use a browser. The choice is a
single config value on the mcp-client row:

```yaml
browserMode: isolated   # or: shared
```

| Mode | What it means | Best for | Ships |
|------|---------------|----------|-------|
| `isolated` | Each agent gets its own private browser context with an empty cookie jar. | Privacy, untrusted agents, heavy parallel workloads, strict separation. | Today |
| `shared` | Agents operate in your real Chrome profile and are logged in as you automatically. | Acting on your behalf (CRM, bookings, purchases) where login continuity matters. | Phase 2 |

## Choosing a mode

Pick **`isolated`** when:

- Agents must not see each other's or your personal browsing.
- You run many independent agents in parallel and want crash containment.
- Sites do not require your personal login to be useful.

Pick **`shared`** when:

- Agents must act as you — fill forms, manage accounts, make bookings — and
  need your authenticated session to do so.
- Login continuity outweighs strict separation.
- You trust your own agents with your live session.

## Trade-offs at a glance

| Concern | `isolated` | `shared` |
|---------|-----------|----------|
| Inherits your login | No | Yes |
| Separation between agents | Strong | None (shared session) |
| Cleanup safety | Easy (close all tabs in context) | Needs identity-based tracking |
| Setup effort | Zero (current) | Requires custom server (Phase 2) |

See `PHASE-1-SCOPE.md` and `PHASE-2-SCOPE.md` for the detailed implementation
plans of each phase.
