import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import core


class IndicatorTests(unittest.TestCase):
    def test_sma_and_ema_known_values(self):
        self.assertEqual(core.sma([1, 2, 3, 4], 3), [None, None, 2.0, 3.0])
        self.assertEqual(core.ema([1, 2, 3, 4], 3), [1, 1.5, 2.25, 3.125])

    def test_rsi_boundaries(self):
        self.assertEqual(core.rsi(list(range(20)), 14)[14:], [100.0] * 6)
        self.assertEqual(core.rsi(list(range(20, 0, -1)), 14)[14:], [0.0] * 6)
        self.assertEqual(core.rsi([10] * 20, 14)[14:], [50.0] * 6)
        self.assertEqual(core.rsi([1, 2, 1, 2, 1], 2), [None, None, 50.0, 75.0, 37.5])

    def test_invalid_price_data_rejected(self):
        for prices in ([1, float('nan')], [1, -3], [0, 1], [1, float('inf')]):
            with self.assertRaises(ValueError):
                core.indicators(prices)

    def test_causal_no_future_leakage(self):
        values = [100 + i + math.sin(i) for i in range(100)]
        self.assertEqual(core.indicators(values)[:70], core.indicators(values[:70]))

    def test_cross_and_equality(self):
        self.assertEqual(core.cross(-1, 2), 'up')
        self.assertEqual(core.cross(0, -2), 'down')
        self.assertEqual(core.cross(-1, 0), 'none')
        self.assertEqual(core.zone(30), 'neutral')
        self.assertEqual(core.zone(70), 'neutral')


if __name__ == '__main__':
    unittest.main()
