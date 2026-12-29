# Safety contract — KRAKEN Research Lab v2

These invariants are mandatory and must be tested on every change.

- `executionEnabled: false`
- `ordersSupported: false`
- `liveExecution: false`
- No private Kraken API endpoints.
- No API keys, secrets, account balances, or personal credentials.
- No order placement, cancellation, amendment, or withdrawal capability.
- No production Worker, Cloudflare binding, Cron, KV, D1, or dashboard modification.
- No change to production risk settings.
- No strategy promotion based solely on training results.
- No automated deployment from this research branch.

The research engine is an offline simulator. It reads local public OHLCVT data and writes reports only. If any future component needs a network connection or execution capability, it must be placed outside this lab and must not be added without an explicit, separately reviewed authorization.

A test failure is a hard stop. Never bypass a failed safety test to obtain a performance result.
