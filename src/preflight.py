from __future__ import annotations

import hashlib
import json
import time
import zipfile
from datetime import date, datetime, time as dt_time, timezone
from pathlib import Path
from typing import Any

import requests

BASE = "https://www.okx.com"
START = date(2026, 10, 1)
END = date(2026, 10, 31)
INSTRUMENT = "BTC-USDT-SWAP"
FAMILY = "BTC-USDT"
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "btc-okx-october-preflight/1.0"

MODULES = {
    1: ("trades", "monthly", "Asia/Shanghai"),
    2: ("candles_1m", "monthly", "Asia/Shanghai"),
    3: ("funding", "monthly", "Asia/Shanghai"),
    4: ("orderbook_400", "daily", "UTC"),
    5: ("orderbook_5000", "daily", "UTC"),
    6: ("orderbook_50", "daily", "UTC"),
    11: ("borrowing_rate", "monthly", "Asia/Shanghai"),
}

def stamp(d: date, end: bool, zone: str) -> int:
    from zoneinfo import ZoneInfo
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

def get_json(path: str, params: dict[str, Any]) -> dict[str, Any]:
    last = None
    for attempt in range(4):
        try:
            r = SESSION.get(BASE + path, params=params, timeout=(20, 90))
            r.raise_for_status()
            payload = r.json()
            if payload.get("code") != "0":
                raise RuntimeError(f"OKX {path}: code={payload.get('code')} msg={payload.get('msg')}")
            return payload
        except Exception as exc:
            last = exc
            time.sleep(2 ** attempt)
    raise RuntimeError(str(last))

def archive_records(value: Any) -> list[dict[str, Any]]:
    found = []
    if isinstance(value, dict):
        if any(k in value for k in ("fileHref", "fileUrl", "downloadUrl")):
            found.append(value)
        for v in value.values():
            found.extend(archive_records(v))
    elif isinstance(value, list):
        for v in value:
            found.extend(archive_records(v))
    out = {}
    for item in found:
        url = item.get("fileHref") or item.get("fileUrl") or item.get("downloadUrl")
        if url:
            out[url] = item
    return list(out.values())

def test_archive_module(module: int, outdir: Path) -> dict[str, Any]:
    label, agg, zone = MODULES[module]
    report = {"module": module, "category": label, "aggregation": agg, "chunks": [], "sample_download": None}
    for first, last in chunks(START, END, agg):
        params = {
            "module": str(module), "instType": "SWAP", "dateAggrType": agg,
            "begin": str(stamp(first, False, zone)), "end": str(stamp(last, True, zone)),
            "instFamilyList": FAMILY,
        }
        payload = get_json("/api/v5/public/market-data-history", params)
        records = archive_records(payload.get("data", payload))
        report["chunks"].append({"start": str(first), "end": str(last), "data_items": len(payload.get("data", [])), "archive_links": len(records)})
        if records and report["sample_download"] is None:
            url = records[0].get("fileHref") or records[0].get("fileUrl") or records[0].get("downloadUrl")
            response = SESSION.get(url, stream=True, timeout=(30, 300))
            response.raise_for_status()
            target = outdir / f"module_{module}_sample.zip"
            digest = hashlib.sha256()
            size = 0
            with target.open("wb") as f:
                for block in response.iter_content(1024 * 1024):
                    if block:
                        f.write(block); digest.update(block); size += len(block)
            if size == 0:
                raise RuntimeError(f"Module {module}: empty archive download")
            zip_ok = zipfile.is_zipfile(target)
            if not zip_ok:
                raise RuntimeError(f"Module {module}: downloaded object is not a ZIP archive")
            members = []
            if zip_ok:
                with zipfile.ZipFile(target) as z:
                    bad = z.testzip()
                    if bad:
                        raise RuntimeError(f"Module {module}: corrupt ZIP member {bad}")
                    members = z.namelist()
                    if not members:
                        raise RuntimeError(f"Module {module}: ZIP contains no members")
            report["sample_download"] = {"bytes": size, "sha256": digest.hexdigest(), "is_zip": zip_ok, "members": members[:10], "url_metadata": {k:v for k,v in records[0].items() if k not in ("fileHref","fileUrl","downloadUrl")}}
            target.unlink(missing_ok=True)
    report["available"] = any(x["archive_links"] for x in report["chunks"])
    return report

def probe(path: str, params: dict[str, Any], name: str) -> dict[str, Any]:
    try:
        payload = get_json(path, params)
        data = payload.get("data", [])
        first = data[0] if data else None
        return {"name": name, "status": "responded", "rows": len(data), "sample": first}
    except Exception as exc:
        return {"name": name, "status": "unavailable_or_rejected", "error": str(exc)}

def main():
    outdir = Path("work/october-2026-preflight")
    outdir.mkdir(parents=True, exist_ok=True)
    start_ms = str(stamp(START, False, "UTC"))
    end_ms = str(stamp(END, True, "UTC"))
    report = {
        "instrument": INSTRUMENT,
        "period_utc": {"start": "2026-10-01T00:00:00Z", "end": "2026-10-31T23:59:59.999Z"},
        "archive_modules": [],
        "historical_api_probes": [],
    }
    for module in MODULES:
        try:
            item = test_archive_module(module, outdir)
        except Exception as exc:
            item = {"module": module, "category": MODULES[module][0], "status": "failed", "error": str(exc)}
        report["archive_modules"].append(item)

    # Historical REST probes are deliberately separated by source. A response with no
    # rows is recorded as such; no missing interval is filled or inferred.
    for bar in ("1m", "5m", "15m", "1H"):
        report["historical_api_probes"].append(probe(
            "/api/v5/market/history-candles",
            {"instId": INSTRUMENT, "bar": bar, "after": end_ms, "before": start_ms, "limit": "1"},
            f"trade_candles_{bar}",
        ))
    report["historical_api_probes"].append(probe(
        "/api/v5/market/history-mark-price-candles",
        {"instId": INSTRUMENT, "bar": "1H", "after": end_ms, "before": start_ms, "limit": "1"},
        "mark_price_candles",
    ))
    report["historical_api_probes"].append(probe(
        "/api/v5/market/history-index-candles",
        {"instId": FAMILY, "bar": "1H", "after": end_ms, "before": start_ms, "limit": "1"},
        "index_price_candles",
    ))
    rubik = [
        ("/api/v5/rubik/stat/contracts/open-interest-history", {"instId": INSTRUMENT, "period": "1H"}, "open_interest_history"),
        ("/api/v5/rubik/stat/taker-volume", {"ccy": "BTC", "instType": "SWAP", "period": "1H"}, "taker_volume"),
        ("/api/v5/rubik/stat/contracts/long-short-account-ratio", {"instId": INSTRUMENT, "period": "1H"}, "long_short_account_ratio"),
        ("/api/v5/rubik/stat/contracts/top-trader-account-ratio", {"instId": INSTRUMENT, "period": "1H"}, "top_trader_account_ratio"),
        ("/api/v5/rubik/stat/contracts/top-trader-position-ratio", {"instId": INSTRUMENT, "period": "1H"}, "top_trader_position_ratio"),
    ]
    for path, params, name in rubik:
        for period in ("1H", "1D"):
            query = dict(params, period=period, begin=start_ms, end=end_ms, limit="1")
            report["historical_api_probes"].append(
                probe(path, query, f"{name}_{period}")
            )

    report_path = outdir / "preflight_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    # Archive module errors are blocking; REST coverage is explicitly audited and
    # recorded without fabricating availability or blocking raw archive validation.
    if any(x.get("status") == "failed" for x in report["archive_modules"]):
        raise SystemExit(1)

if __name__ == "__main__":
    main()
