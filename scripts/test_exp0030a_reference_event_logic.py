"""Synthetic preflight tests for EXP-0030A event-label semantics.

These tests intentionally do not inspect market data. They verify event timing,
boundary handling, direction and gap exclusion before the full-data workflow.
"""
import unittest


def price_level_events(prev_close, high, low, close, level, tolerance):
    if tolerance < 0:
        raise ValueError("tolerance must be non-negative")
    touch = low <= level + tolerance and high >= level - tolerance
    up_through = prev_close <= level and close > level + tolerance
    down_through = prev_close >= level and close < level - tolerance
    failed_up = high > level + tolerance and close <= level
    failed_down = low < level - tolerance and close >= level
    return {
        "touch": bool(touch),
        "close_through_up": bool(up_through),
        "close_through_down": bool(down_through),
        "failed_up": bool(failed_up),
        "failed_down": bool(failed_down),
    }


def threshold_cross(prev_value, value, threshold):
    if prev_value is None or value is None:
        return None
    if prev_value <= threshold < value:
        return "cross_up"
    if prev_value >= threshold > value:
        return "cross_down"
    return None


def contiguous_bar_mask(timestamps_ms, interval_ms=300_000):
    """Return True only when adjacent timestamps are exactly one interval apart."""
    return [False] + [
        timestamps_ms[i] - timestamps_ms[i - 1] == interval_ms
        for i in range(1, len(timestamps_ms))
    ]


class PriceEventTests(unittest.TestCase):
    def test_exact_boundary_touch(self):
        x = price_level_events(101, 100, 99, 100.5, 100, 0)
        self.assertTrue(x["touch"])

    def test_close_through_requires_close_beyond_tolerance(self):
        self.assertFalse(price_level_events(99, 101, 98, 100.05, 100, .1)["close_through_up"])
        self.assertTrue(price_level_events(99, 101, 98, 100.11, 100, .1)["close_through_up"])

    def test_failed_up_break_reentry(self):
        x = price_level_events(99, 101, 98, 99.8, 100, .1)
        self.assertTrue(x["failed_up"])
        self.assertFalse(x["close_through_up"])

    def test_failed_down_break_reentry(self):
        x = price_level_events(101, 102, 98, 100.2, 100, .1)
        self.assertTrue(x["failed_down"])
        self.assertFalse(x["close_through_down"])

    def test_indicator_cross_direction(self):
        self.assertEqual(threshold_cross(49, 51, 50), "cross_up")
        self.assertEqual(threshold_cross(51, 49, 50), "cross_down")
        self.assertIsNone(threshold_cross(49, 50, 50))

    def test_no_cross_when_previous_value_missing(self):
        self.assertIsNone(threshold_cross(None, 60, 50))

    def test_gaps_are_not_contiguous(self):
        ts = [0, 300_000, 600_000, 1_200_000]
        self.assertEqual(contiguous_bar_mask(ts), [False, True, True, False])

    def test_negative_tolerance_rejected(self):
        with self.assertRaises(ValueError):
            price_level_events(1, 1, 1, 1, 1, -.1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
