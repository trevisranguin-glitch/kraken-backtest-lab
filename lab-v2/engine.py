"""Offline causal backtest engine. No network or order execution capability."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Callable, Iterable
import hashlib
import json

SAFETY = {
    "executionEnabled": False,
    "ordersSupported": False,
    "liveExecution": False,
}


@dataclass(frozen=True)
class Candle:
    timestamp: int
    open: float
    high: float
    low: float
    close: float
    volume: float
    trades: int


@dataclass(frozen=True)
class Costs:
    fee_bps_per_side: float = 26.0
    slippage_bps_per_side: float = 5.0

    def __post_init__(self):
        if self.fee_bps_per_side < 0 or self.slippage_bps_per_side < 0:
            raise ValueError("costs must be non-negative")
        if self.fee_bps_per_side + self.slippage_bps_per_side >= 10000:
            raise ValueError("costs must be below 10000 bps per side")


def validate_candles(candles: Iterable[Candle], interval_seconds: int) -> list[Candle]:
    if not isinstance(interval_seconds, int) or interval_seconds <= 0:
        raise ValueError("interval_seconds must be a positive integer")
    rows = list(candles)
    if not rows:
        raise ValueError("dataset is empty")
    previous = None
    for index, bar in enumerate(rows):
        values = (bar.open, bar.high, bar.low, bar.close, bar.volume)
        if not all(isinstance(v, (int, float)) for v in values):
            raise ValueError(f"row {index}: non-numeric values")
        if bar.timestamp < 0 or bar.timestamp % interval_seconds:
            raise ValueError(f"row {index}: timestamp misaligned")
        if previous is not None and bar.timestamp <= previous:
            raise ValueError(f"row {index}: duplicate or non-chronological timestamp")
        if min(bar.open, bar.high, bar.low, bar.close) <= 0:
            raise ValueError(f"row {index}: prices must be positive")
        if bar.volume < 0 or bar.trades < 0:
            raise ValueError(f"row {index}: volume/trades must be non-negative")
        if bar.high < max(bar.open, bar.close, bar.low):
            raise ValueError(f"row {index}: invalid high")
        if bar.low > min(bar.open, bar.close, bar.high):
            raise ValueError(f"row {index}: invalid low")
        previous = bar.timestamp
    return rows


def dataset_fingerprint(candles: Iterable[Candle]) -> str:
    payload = "".join(
        f"{b.timestamp},{b.open:.12g},{b.high:.12g},{b.low:.12g},"
        f"{b.close:.12g},{b.volume:.12g},{b.trades}\n"
        for b in candles
    ).encode()
    return hashlib.sha256(payload).hexdigest()


def simulate(
    candles: list[Candle],
    signal: Callable[[list[Candle], int], bool],
    costs: Costs = Costs(),
    initial_cash: float = 1000.0,
    start_index: int = 1,
    end_index: int | None = None,
) -> dict:
    """Long-only all-in/all-out simulation; signal sees bars only through t-1.

    A signal at index i-1 is executed at bar i open. Any final open position is
    liquidated at the last bar close, with exit slippage and fee charged.
    """
    if initial_cash <= 0:
        raise ValueError("initial_cash must be positive")
    if len(candles) < 2:
        raise ValueError("at least two candles are required")
    end = len(candles) - 1 if end_index is None else end_index
    if start_index < 1 or end < start_index or end >= len(candles):
        raise ValueError("invalid simulation window")

    fee = costs.fee_bps_per_side / 10000
    slip = costs.slippage_bps_per_side / 10000
    cash, units, entry_price = initial_cash, 0.0, None
    ledger = []
    equity = []

    for i in range(start_index, end + 1):
        # Causal contract: the strategy receives only completed candles before i.
        should_hold = bool(signal(candles[:i], i - 1))
        raw_open = candles[i].open
        if should_hold and units == 0:
            fill = raw_open * (1 + slip)
            units = cash * (1 - fee) / fill
            cash = 0.0
            entry_price = fill
            ledger.append({"side": "BUY", "timestamp": candles[i].timestamp,
                           "fill_price": fill, "fee_bps": costs.fee_bps_per_side})
        elif not should_hold and units > 0:
            fill = raw_open * (1 - slip)
            gross = units * fill
            cash = gross * (1 - fee)
            ledger.append({"side": "SELL", "timestamp": candles[i].timestamp,
                           "fill_price": fill, "fee_bps": costs.fee_bps_per_side,
                           "pnl_cash": cash})
            units, entry_price = 0.0, None
        mark = cash + units * candles[i].close
        equity.append({"timestamp": candles[i].timestamp, "equity": mark})

    if units > 0:
        fill = candles[end].close * (1 - slip)
        cash = units * fill * (1 - fee)
        ledger.append({"side": "FORCED_LIQUIDATION", "timestamp": candles[end].timestamp,
                       "fill_price": fill, "fee_bps": costs.fee_bps_per_side})
        units = 0.0
        equity.append({"timestamp": candles[end].timestamp, "equity": cash})

    peak = initial_cash
    max_drawdown = 0.0
    for point in equity:
        peak = max(peak, point["equity"])
        max_drawdown = min(max_drawdown, point["equity"] / peak - 1)
    final_equity = cash
    return {
        **SAFETY,
        "initial_cash": initial_cash,
        "final_equity": final_equity,
        "return_pct": (final_equity / initial_cash - 1) * 100,
        "max_drawdown_pct": max_drawdown * 100,
        "trade_events": len(ledger),
        "ledger": ledger,
        "costs": asdict(costs),
        "data_sha256": dataset_fingerprint(candles),
        "window": {"start_index": start_index, "end_index": end},
    }


def report_json(result: dict) -> str:
    if result.get("executionEnabled") is not False or result.get("ordersSupported") is not False:
        raise ValueError("safety invariant violated")
    return json.dumps(result, indent=2, sort_keys=True)
