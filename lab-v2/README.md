# KRAKEN Research Lab v2

A clean, isolated, deterministic research environment. This directory is not imported by the production Worker, Cloudflare control application, or any live execution path.

## Design rules

1. **Data before strategy.** Every dataset is immutable, timestamped, checksummed and accompanied by a validation manifest.
2. **Causal simulation.** A signal computed from candle *t* can execute no earlier than the open of candle *t+1*.
3. **No silent data repair.** Invalid candles fail validation. Gaps are reported, never synthesized.
4. **No parameter mining.** Hypotheses, costs, folds and acceptance criteria are registered before evaluation.
5. **Out-of-sample first.** Training, validation and final holdout periods are chronologically disjoint. The final holdout is opened once after the research design is frozen.
6. **Reproducibility.** Each run records source hashes, configuration, code revision, costs and per-trade ledger.
7. **Safety by construction.** The lab has no Kraken private API client, credentials, order endpoint, or execution adapter.

## Initial scope

- Offline CSV ingestion and integrity checks.
- Common-timestamp alignment across markets.
- Long-only, single-position accounting engine with explicit costs.
- Strategy interface based on completed candles only.
- Walk-forward evaluation and a frozen final holdout.
- Unit tests and CI.

No strategy is shipped as a recommendation or presumed profitable. Strategy research begins only after real archive data has passed validation.

## Run tests

```bash
python -m unittest discover -s lab-v2/tests -v
```

## Input schema

Headerless CSV columns:

`timestamp,open,high,low,close,volume,trades`

Timestamp is Unix seconds, aligned to the selected interval. Prices must be positive, volume and trade count non-negative. Each source file must be strictly chronological. Kraken may omit intervals with no trades; these gaps remain visible.

## Status

Foundation only. No historical archive is bundled, and no performance claim is made.
