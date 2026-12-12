from __future__ import annotations

import hashlib
import json
import time
import zipfile
from datetime import date, datetime, time as dt_time, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import requests

BASE = "https://www.okx.com"
START = date(2026, 10, 1)
END = date(2026, 10, 31)
INSTRUMENT = "BTC-USDT-SWAP"
FAMILY = "BTC-USDT"
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "btc-okx-october-preflight/2.0"

# Archive module 11 is spot-margin borrowing-rate data, not a SWAP family archive.
MODULES = {
    1: ("trades", "monthly", "Asia/Shanghai", "SWAP", {"instFamilyList": FAMILY}),
    2: ("candles_1m", "monthly", "Asia/Shanghai", "SWAP", {"instFamilyList": FAMILY}),
    3: ("funding", "monthly", "Asia/Shanghai", "SWAP", {"instFamilyList": FAMILY}),
    4: ("orderbook_400", "daily", "UTC", "SWAP", {"instFamilyList": FAMILY}),
    5: ("orderbook_5000", "daily", "UTC", "SWAP", {"instFamilyList": FAMILY}),
    6: ("orderbook_50", "daily", "UTC", "SWAP", {"instFamilyList": FAMILY}),
    11: ("borrowing_rate", "monthly", "Asia/Shanghai", "SPOT", {"instIdList": "BTC-USDT"}),
}

LINK_KEYS = ("fileHref", "fileUrl", "downloadUrl", "download_url", "file_url", "href", "url")


def stamp(d: date, end: bool, zone: str) -> int:
    tz = timezone.utc if zone == "UTC" else ZoneInfo(zone)
    value = datetime.combine(d, dt_time.max if end else dt_time.min, tzinfo=tz)
    return int(value.timestamp() * 1000)


def chunks(start: date, end: date, aggregation: str):
    cur = start
    while cur <= end:
        if aggregation == "daily":
            stop = min(end, date.fromordinal(cur.toordinal() + 9))
        else:
            month_num = cur.year * 12 + cur.month - 1 + 9
            next_month = date(month_num // 12 + (month_num % 12 == 11), month_num % 12 + 2 if month_num % 12 < 11 else 1, 1)
            stop = min(end, date.fromordinal(next_month.toordinal() - 1))
        yield cur, stop
        cur = date.fromordinal(stop.toordinal() + 1)


def archive_params(module: int, first: date, last: date) -> dict[str, str]:
    label, aggregation, zone, inst_type, instrument_filter = MODULES[module]
    params = {
        "module": str(module),
        "instType": inst_type,
        "dateAggrType": aggregation,
        "begin": str(stamp(first, False, zone)),
        "end": str(stamp(last, True, zone)),
    }
    params.update(instrument_filter)
    return params


def get_json(path: str, params: dict[str, Any]) -> dict[str, Any]:
    last = None
    for attempt in range(4):
        try:
            response = SESSION.get(BASE + path, params=params, timeout=(20, 90))
            if response.status_code >= 400:
                raise RuntimeError(f"HTTP {response.status_code} for {path}: {response.text[:1200]}")
            payload = response.json()
            if payload.get("code") != "0":
                raise RuntimeError(f"OKX {path}: code={payload.get('code')} msg={payload.get('msg')} response={json.dumps(payload)[:1200]}")
            return payload
        except Exception as exc:
            last = exc
            if attempt < 3:
                time.sleep(2 ** attempt)
    raise RuntimeError(str(last))


def _walk_records(value: Any, found: list[dict[str, Any]]) -> None:
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.startswith(("{", "[")):
            try:
                _walk_records(json.loads(stripped), found)
            except (ValueError, TypeError):
                pass
        return
    if isinstance(value, dict):
        if any(value.get(key) for key in LINK_KEYS):
            found.append(value)
        for child in value.values():
            _walk_records(child, found)
    elif isinstance(value, list):
        for child in value:
            _walk_records(child, found)


def archive_records(value: Any) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    _walk_records(value, found)
    unique: dict[str, dict[str, Any]] = {}
    for item in found:
        url = next((item.get(key) for key in LINK_KEYS if item.get(key)), None)
        if url:
            unique[str(url)] = item
    return list(unique.values())


def endpoint_specs(start_ms: str, end_ms: str) -> list[tuple[str, str, dict[str, str]]]:
    # OKX pagination uses after=older-than and before=newer-than; the bounds are
    # deliberately reversed in the query to cover the requested October interval.
    specs: list[tuple[str, str, dict[str, str]]] = []
    for bar in ("1m", "5m", "15m", "1H"):
        specs.append((f"trade_candles_{bar}", "/api/v5/market/history-candles",
                      {"instId": INSTRUMENT, "bar": bar, "after": end_ms, "before": start_ms, "limit": "1"}))
    for bar in ("1m", "1H"):
        specs.append((f"mark_price_candles_{bar}", "/api/v5/market/history-mark-price-candles",
                      {"instId": INSTRUMENT, "bar": bar, "after": end_ms, "before": start_ms, "limit": "1"}))
        specs.append((f"index_price_candles_{bar}", "/api/v5/market/history-index-candles",
                      {"instId": FAMILY, "bar": bar, "after": end_ms, "before": start_ms, "limit": "1"}))

    # Rubik endpoints use different identifiers: currency-wide series use ccy;
    # contract-specific series use instId. The top-trader paths are distinct.
    rubik = [
        ("open_interest_history_1H", "/api/v5/rubik/stat/contracts/open-interest-history",
         {"instId": INSTRUMENT, "period": "1H"}),
        ("open_interest_history_1D", "/api/v5/rubik/stat/contracts/open-interest-history",
         {"instId": INSTRUMENT, "period": "1D"}),
        ("taker_volume_contracts_1H", "/api/v5/rubik/stat/taker-volume",
         {"ccy": "BTC", "instType": "CONTRACTS", "period": "1H"}),
        ("taker_volume_contracts_1D", "/api/v5/rubik/stat/taker-volume",
         {"ccy": "BTC", "instType": "CONTRACTS", "period": "1D"}),
        ("taker_volume_contract_specific_1H", "/api/v5/rubik/stat/taker-volume-contract",
         {"instId": INSTRUMENT, "period": "1H"}),
        ("long_short_currency_1H", "/api/v5/rubik/stat/contracts/long-short-account-ratio",
         {"ccy": "BTC", "period": "1H"}),
        ("long_short_contract_accounts_1H", "/api/v5/rubik/stat/contracts/long-short-account-ratio-contract",
         {"instId": INSTRUMENT, "period": "1H"}),
        ("top_trader_account_ratio_1H", "/api/v5/rubik/stat/contracts/long-short-account-ratio-contract-top-trader",
         {"instId": INSTRUMENT, "period": "1H"}),
        ("top_trader_position_ratio_1H", "/api/v5/rubik/stat/contracts/long-short-position-ratio-contract-top-trader",
         {"instId": INSTRUMENT, "period": "1H"}),
        ("contracts_open_interest_volume_1H", "/api/v5/rubik/stat/contracts/open-interest-volume",
         {"ccy": "BTC", "period": "1H"}),
    ]
    probe_day = date(2026, 10, 31)
    one_hour_begin = str(stamp(probe_day, False, "UTC") + 22 * 60 * 60 * 1000)
    one_hour_end = str(stamp(probe_day, False, "UTC") + 23 * 60 * 60 * 1000)
    one_day_begin = str(stamp(probe_day, False, "UTC"))
    one_day_end = str(stamp(probe_day, True, "UTC"))
    for name, path, base_params in rubik:
        begin, end = (one_day_begin, one_day_end) if base_params.get("period") == "1D" else (one_hour_begin, one_hour_end)
        params = dict(base_params, begin=begin, end=end, limit="1")
        specs.append((name, path, params))

    # Public liquidation endpoint is a recent snapshot/history feed, not proof of
    # full-month historical coverage. The report labels it accordingly.
    specs.append(("liquidation_orders_recent_only", "/api/v5/public/liquidation-orders",
                  {"instType": "SWAP", "uly": FAMILY, "state": "filled", "limit": "1"}))
    return specs


def probe(path: str, params: dict[str, Any], name: str) -> dict[str, Any]:
    try:
        payload = get_json(path, params)
        data = payload.get("data", [])
        return {
            "name": name,
            "status": "responded" if data else "responded_empty",
            "rows": len(data),
            "sample": data[0] if data else None,
            "request": {"path": path, "params": params},
            "coverage_note": "Recent-only endpoint; does not establish October historical coverage."
            if name == "liquidation_orders_recent_only" else "One-row endpoint validation only; full-month pagination/coverage is a separate collection step.",
        }
    except Exception as exc:
        return {"name": name, "status": "request_error", "error": str(exc),
                "request": {"path": path, "params": params}}


def test_archive_module(module: int, outdir: Path) -> dict[str, Any]:
    label = MODULES[module][0]
    report: dict[str, Any] = {"module": module, "category": label, "chunks": [], "sample_download": None}
    for first, last in chunks(START, END, MODULES[module][1]):
        params = archive_params(module, first, last)
        payload = get_json("/api/v5/public/market-data-history", params)
        records = archive_records(payload)
        data = payload.get("data", [])
        chunk_report = {
            "start": str(first), "end": str(last), "data_items": len(data),
            "archive_links": len(records),
            "response_data_sample": data[0] if data else None,
        }
        report["chunks"].append(chunk_report)
        if records and report["sample_download"] is None:
            url = next(records[0].get(k) for k in LINK_KEYS if records[0].get(k))
            response = SESSION.get(url, stream=True, timeout=(30, 300))
            response.raise_for_status()
            target = outdir / f"module_{module}_sample.bin"
            digest = hashlib.sha256()
            size = 0
            prefix = b""
            with target.open("wb") as handle:
                for block in response.iter_content(1024 * 1024):
                    if block:
                        if len(prefix) < 64:
                            prefix += block[:64-len(prefix)]
                        handle.write(block)
                        digest.update(block)
                        size += len(block)
            magic = prefix[:8]
            file_type = ("zip" if magic.startswith(b"PK\\x03\\x04") or magic.startswith(b"PK\\x05\\x06") else "gzip" if magic.startswith(b"\\x1f\\x8b") else "zstd" if magic.startswith(b"\\x28\\xb5\\x2f\\xfd") else "parquet" if magic.startswith(b"PAR1") else "unknown")
            report["sample_download"] = {"bytes": size, "sha256": digest.hexdigest(), "file_type_by_magic": file_type, "content_type": response.headers.get("Content-Type"), "content_disposition": response.headers.get("Content-Disposition"), "final_url": response.url.split("?")[0], "first_32_bytes_hex": prefix[:32].hex(), "url_metadata": {k: v for k, v in records[0].items() if k not in LINK_KEYS}}
            if not size or file_type == "unknown":
                report["sample_download"]["validation"] = "unknown_format_requires_inspection"
            elif file_type == "zip":
                with zipfile.ZipFile(target) as archive:
                    bad = archive.testzip()
                    members = archive.namelist()
                    report["sample_download"]["members"] = members[:10]
                    if bad or not members:
                        raise RuntimeError(f"Module {module}: invalid ZIP contents (bad_member={bad})")
                report["sample_download"]["validation"] = "valid_zip"
            else:
                report["sample_download"]["validation"] = f"recognized_{file_type}"
            target.unlink(missing_ok=True)            target.unlink(missing_ok=True)
    report["available"] = any(item["archive_links"] for item in report["chunks"])
    report["status"] = "files_found" if report["available"] else "no_archive_links_returned"
    return report


def main() -> None:
    outdir = Path("work/october-2026-preflight")
    outdir.mkdir(parents=True, exist_ok=True)
    start_ms = str(stamp(START, False, "UTC"))
    end_ms = str(stamp(END, True, "UTC"))
    report: dict[str, Any] = {
        "instrument": INSTRUMENT,
        "period_utc": {"start": "2026-10-01T00:00:00Z", "end": "2026-10-31T23:59:59.999Z"},
        "archive_modules": [],
        "historical_api_probes": [],
        "coverage_policy": {
            "one_row_probes_validate_endpoint_and_parameters_only": True,
            "full_month_data_requires_pagination_and_continuity_audit": True,
            "liquidation_orders_endpoint_is_not_treated_as_full_month_history": True,
        },
    }
    for module in MODULES:
        try:
            item = test_archive_module(module, outdir)
        except Exception as exc:
            item = {"module": module, "category": MODULES[module][0], "status": "request_error", "error": str(exc)}
        report["archive_modules"].append(item)

    for name, path, params in endpoint_specs(start_ms, end_ms):
        report["historical_api_probes"].append(probe(path, params, name))

    report_path = outdir / "preflight_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))

    # A broken request or invalid endpoint is a test failure. A valid endpoint
    # returning no rows/files is recorded distinctly as a coverage gap, not hidden.
    archive_errors = [x for x in report["archive_modules"] if x.get("status") == "request_error"]
    endpoint_errors = [x for x in report["historical_api_probes"] if x.get("status") == "request_error"]
    if archive_errors or endpoint_errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
