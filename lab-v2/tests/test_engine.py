import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import Candle, Costs, simulate, validate_candles


def bars():
    return [
        Candle(0, 100, 102, 99, 101, 10, 4),
        Candle(3600, 101, 103, 100, 102, 12, 5),
        Candle(7200, 102, 104, 101, 103, 11, 5),
        Candle(10800, 103, 104, 98, 99, 14, 8),
    ]


class EngineTests(unittest.TestCase):
    def test_validates_candles_and_reports_gaps_by_preserving_rows(self):
        rows = validate_candles(bars(), 3600)
        self.assertEqual(len(rows), 4)

    def test_rejects_non_chronological_rows(self):
        with self.assertRaisesRegex(ValueError, "non-chronological"):
            validate_candles([bars()[1], bars()[0]], 3600)

    def test_rejects_bad_ohlc(self):
        bad = [Candle(0, 100, 90, 95, 101, 1, 1)]
        with self.assertRaisesRegex(ValueError, "invalid high"):
            validate_candles(bad, 3600)

    def test_causal_signal_receives_only_past_bars(self):
        seen = []
        def signal(history, index):
            seen.append((index, len(history)))
            return index == 1
        result = simulate(bars(), signal, Costs(0, 0), initial_cash=1000)
        self.assertEqual(seen, [(0, 1), (1, 2), (2, 3)])
        self.assertEqual(result["executionEnabled"], False)
        self.assertEqual(result["ordersSupported"], False)
        self.assertEqual(result["liveExecution"], False)
        self.assertEqual([x["side"] for x in result["ledger"]], ["BUY", "FORCED_LIQUIDATION"])

    def test_costs_must_be_nonnegative(self):
        with self.assertRaisesRegex(ValueError, "non-negative"):
            Costs(-1, 0)

    def test_costs_are_charged_on_entry_and_exit(self):
        result = simulate(bars(), lambda history, i: i == 1, Costs(100, 0), 1000)
        self.assertLess(result["final_equity"], 1000)

    def test_report_contains_data_fingerprint(self):
        result = simulate(bars(), lambda history, i: False)
        self.assertEqual(len(result["data_sha256"]), 64)


if __name__ == "__main__":
    unittest.main()
