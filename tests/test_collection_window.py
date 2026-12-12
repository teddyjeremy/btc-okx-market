from datetime import date, timedelta
import unittest

from src.collect import MODULES as COLLECT_MODULES, period_chunks, boundaries, safe_name, find_file_records
from src.preflight import (
    MODULES as PREFLIGHT_MODULES,
    chunks,
    START,
    END,
    stamp,
    archive_params,
    archive_records,
    endpoint_specs,
)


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
        self.assertEqual(list(chunks(START, END, "monthly")), [(START, END)])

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

    def test_module_6_names_are_unique_per_day(self):
        first = safe_name({'filename': 'BTC-USDT-SWAP.OK.csv.gz', 'dateTs': '1791590400000'}, 6, 1)
        second = safe_name({'filename': 'BTC-USDT-SWAP.OK.csv.gz', 'dateTs': '1791504000000'}, 6, 2)
        self.assertNotEqual(first, second)
        self.assertTrue(first.endswith('.csv.gz'))
    def test_module_11_uses_spot_all_margin_daily_archive(self):
        params = archive_params(11, START, END)
        self.assertEqual(params["instType"], "SPOT")
        self.assertEqual(params["instIdList"], "ANY")
        self.assertEqual(PREFLIGHT_MODULES[11][1], "daily")
        self.assertNotIn("instFamilyList", params)

    def test_module_6_daily_and_monthly_not_used(self):
        self.assertEqual(PREFLIGHT_MODULES[6][1], "daily")

    def test_collector_parser_reads_okx_url_records(self):
        payload = {'data': [{'details': [{'groupDetails': [{
            'filename': 'BTC-USDT-SWAP-L2orderbook-400lv-2026-10-10.tar.gz',
            'url': 'https://example.test/orderbook.tar.gz',
        }]}]}]}
        records = find_file_records(payload)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]['url'], 'https://example.test/orderbook.tar.gz')
    def test_archive_parser_handles_nested_json_details(self):
        payload = {
            "data": [{
                "details": '[{"fileName":"trades.zip","fileHref":"https://example.test/trades.zip"}]'
            }]
        }
        records = archive_records(payload)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["fileName"], "trades.zip")

    def test_probe_matrix_covers_required_market_data(self):
        specs = endpoint_specs("1790812800000", "1793491199999")
        names = {name for name, _, _ in specs}
        expected = {
            "trade_candles_1m", "trade_candles_5m", "trade_candles_15m", "trade_candles_1H",
            "mark_price_candles_1m", "mark_price_candles_1H",
            "index_price_candles_1m", "index_price_candles_1H",
            "open_interest_history_1H", "open_interest_history_1D",
            "taker_volume_contracts_1H", "taker_volume_contracts_1D",
            "taker_volume_contract_specific_1H", "taker_volume_contract_specific_1D",
            "long_short_currency_1H", "long_short_currency_1D", "long_short_contract_accounts_1H", "long_short_contract_accounts_1D",
            "top_trader_account_ratio_1H", "top_trader_account_ratio_1D", "top_trader_position_ratio_1H", "top_trader_position_ratio_1D",
            "contracts_open_interest_volume_1H", "contracts_open_interest_volume_1D", "liquidation_orders_recent_only",
        }
        self.assertTrue(expected.issubset(names))

    def test_archive_parser_handles_okx_l2_url_field(self):
        payload = {
            'data': [{'details': [{'groupDetails': [{
                'filename': 'BTC-USDT-SWAP-L2orderbook-400lv-2026-10-10.tar.gz',
                'url': 'https://example.test/orderbook.tar.gz',
            }]}]}]
        }
        records = archive_records(payload)
        self.assertEqual(len(records), 1)
        self.assertTrue(records[0]['filename'].endswith('.tar.gz'))
        self.assertEqual(records[0]['url'], 'https://example.test/orderbook.tar.gz')
    def test_rubik_requests_use_correct_identifiers_and_paths(self):
        specs = {name: (path, params) for name, path, params in endpoint_specs("1", "2")}
        path, params = specs["taker_volume_contracts_1H"]
        self.assertEqual(path, "/api/v5/rubik/stat/taker-volume")
        self.assertEqual(params["instType"], "CONTRACTS")
        self.assertEqual(params["ccy"], "BTC")
        path, params = specs["long_short_contract_accounts_1H"]
        self.assertTrue(path.endswith("long-short-account-ratio-contract"))
        self.assertEqual(params["instId"], "BTC-USDT-SWAP")
        self.assertTrue(specs["top_trader_account_ratio_1H"][0].endswith(
            "long-short-account-ratio-contract-top-trader"))
        self.assertTrue(specs["top_trader_position_ratio_1H"][0].endswith(
            "long-short-position-ratio-contract-top-trader"))


if __name__ == "__main__":
    unittest.main()
