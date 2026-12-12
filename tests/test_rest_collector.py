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


    def test_rubik_daily_fetch_uses_supported_period_parameter(self):
        day = collect_rest.date(2026, 10, 1)
        with patch.object(collect_rest, "request_json", return_value={"data": [["1790812800000", "1"]]} ) as request:
            collect_rest.fetch_rubik(
                "open_interest_history_1Dutc",
                "/api/v5/rubik/stat/contracts/open-interest-history",
                {"instId": collect_rest.INSTRUMENT},
                "1Dutc",
                day,
            )
        params = request.call_args.args[1]
        self.assertEqual(params["period"], "1Dutc")
        self.assertEqual(params["begin"], str(collect_rest.to_ms(day) - 1))
        self.assertEqual(params["end"], str(collect_rest.to_ms(day, True) + 1))


    def test_rubik_fetch_includes_midnight_daily_row_and_filters_adjacent_day(self):
        day = collect_rest.date(2026, 10, 1)
        midnight = collect_rest.to_ms(day)
        rows = [
            [str(midnight - 1), "outside-before"],
            [str(midnight), "inside"],
            [str(collect_rest.to_ms(day, True) + 1), "outside-after"],
        ]
        with patch.object(collect_rest, "request_json", return_value={"data": rows}):
            result = collect_rest.fetch_rubik(
                "open_interest_history_1Dutc",
                "/api/v5/rubik/stat/contracts/open-interest-history",
                {"instId": collect_rest.INSTRUMENT},
                "1Dutc",
                day,
            )
        self.assertEqual(result, [[str(midnight), "inside"]])

    def test_upload_replaces_existing_remote_file(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        api = Mock()
        api.file_exists.return_value = True
        with TemporaryDirectory() as directory:
            local = Path(directory) / "sample.jsonl.gz"
            local.write_bytes(b"new-data")
            with patch.object(collect_rest, "REPO_ID", "test/dataset"):
                result = collect_rest.upload(api, local, "raw/sample.jsonl.gz", False)
        api.upload_file.assert_called_once()
        self.assertEqual(result["status"], "replaced_verified")

    def test_open_interest_rows_have_named_columns(self):
        rows = [["1790812800000", "10", "0.1", "1000"]]
        result = collect_rest.normalize_rows("open_interest_history_1Dutc", rows)
        self.assertEqual(
            result[0],
            {"ts": "1790812800000", "oi_contracts": "10", "oi_ccy": "0.1", "oi_usd": "1000"},
        )

    def test_taker_volume_rows_preserve_buy_sell_direction(self):
        rows = [["1790812800000", "12", "15"]]
        result = collect_rest.normalize_rows("taker_volume_contracts_1Dutc", rows)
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
