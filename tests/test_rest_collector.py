import unittest
from unittest.mock import Mock, patch

from src import collect_rest


class RestCollectorTests(unittest.TestCase):
    def test_illegal_time_range_is_not_retried(self):
        response = Mock()
        response.status_code = 200
        response.json.return_value = {"code": "50030", "msg": "Illegal time range"}
        with patch.object(collect_rest.SESSION, "get", return_value=response) as get:
            with self.assertRaises(collect_rest.InvalidTimeRange):
                collect_rest.request_json("/api/v5/rubik/stat/example", {})
        get.assert_called_once()

    def test_open_interest_rows_have_named_columns(self):
        rows = [["1790812800000", "10", "0.1", "1000"]]
        result = collect_rest.normalize_rows("open_interest_history_1Dutc", rows)
        self.assertEqual(
            result[0],
            {"ts": "1790812800000", "oi_contracts": "10", "oi_ccy": "0.1", "oi_usd": "1000"},
        )

    def test_taker_volume_rows_preserve_buy_sell_direction(self):
        rows = [["1790812800000", "12", "15"]]
        result = collect_rest.normalize_rows("taker_volume_contracts_1D", rows)
        self.assertEqual(
            result[0],
            {"ts": "1790812800000", "sell_volume": "12", "buy_volume": "15"},
        )

    def test_top_trader_rows_have_named_ratio(self):
        rows = [["1790812800000", "1.23"]]
        result = collect_rest.normalize_rows("top_trader_account_ratio_1Dutc", rows)
        self.assertEqual(
            result[0],
            {"ts": "1790812800000", "top_trader_long_short_account_ratio": "1.23"},
        )


if __name__ == "__main__":
    unittest.main()
