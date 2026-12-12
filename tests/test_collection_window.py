from datetime import date, timedelta
import unittest

from src.collect import MODULES as COLLECT_MODULES, period_chunks, boundaries
from src.preflight import MODULES as PREFLIGHT_MODULES, chunks, START, END, stamp


class OctoberWindowTests(unittest.TestCase):
    def test_fixed_october_window(self):
        self.assertEqual(START, date(2026, 10, 1))
        self.assertEqual(END, date(2026, 10, 31))

    def test_archive_modules_match(self):
        self.assertEqual(set(COLLECT_MODULES), set(PREFLIGHT_MODULES))
        self.assertEqual(set(COLLECT_MODULES), {1, 2, 3, 4, 5, 6, 11})

    def test_daily_chunks_are_at_most_ten_days_and_contiguous(self):
        actual = list(chunks(START, END, "daily"))
        self.assertEqual(actual[0][0], START)
        self.assertEqual(actual[-1][1], END)
        for i, (first, last) in enumerate(actual):
            self.assertLessEqual((last - first).days + 1, 10)
            if i:
                self.assertEqual(first, actual[i - 1][1] + timedelta(days=1))

    def test_monthly_chunks_cover_entire_window(self):
        actual = list(chunks(START, END, "monthly"))
        self.assertEqual(actual, [(START, END)])

    def test_collector_and_preflight_chunking_agree(self):
        for aggregation in ("daily", "monthly"):
            self.assertEqual(
                list(period_chunks(START, END, aggregation)),
                list(chunks(START, END, aggregation)),
            )

    def test_utc_boundaries_are_exact(self):
        begin, finish = boundaries(START, END, "UTC")
        self.assertEqual(begin, str(stamp(START, False, "UTC")))
        self.assertEqual(finish, str(stamp(END, True, "UTC")))

    def test_orderbook_modules_use_daily_windows(self):
        for module in (4, 5, 6):
            self.assertEqual(COLLECT_MODULES[module][1], "daily")


if __name__ == "__main__":
    unittest.main()
