from __future__ import annotations

import csv
import gzip
import json
import os
import shutil
import statistics
import tempfile
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from huggingface_hub import hf_hub_download

REPO = "ndeda/btc-okx-market-data"
START_MS = int(datetime(2026, 10, 1, tzinfo=timezone.utc).timestamp() * 1000)
END_MS = int(datetime(2026, 11, 1, tzinfo=timezone.utc).timestamp() * 1000)
OUT = Path("research-output/q1-coverage-audit.json")
UTC_MINUTES = 31 * 24 * 60


def new_cache():
    return tempfile.mkdtemp(prefix="hf-q1-audit-")


def download(path: str, cache_dir: str):
    return Path(hf_hub_download(repo_id=REPO, repo_type="dataset", filename=path,
                                cache_dir=cache_dir, token=os.getenv("HF_TOKEN") or None))


def audit_trades():
    repo_path = "raw/okx/trades/2026/10/BTC-USDT-SWAP-trades-2026-10.zip"
    cache = new_cache()
    result = {"repo_path": repo_path}
    try:
        archive_path = download(repo_path, cache)
        minute_counts = Counter()
        side_counts = Counter()
        side_volume = Counter()
        total = before = inside = after = 0
        first = last = None
        prev_ts = None
        out_of_order = 0
        same_ms_pairs = 0
        bad_rows = 0
        with zipfile.ZipFile(archive_path) as zf:
            names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
            if len(names) != 1:
                raise RuntimeError(f"Expected one CSV member, found {names}")
            member = names[0]
            with zf.open(member) as raw:
                import io
                text = io.TextIOWrapper(raw, encoding="utf-8-sig", errors="replace", newline="")
                reader = csv.DictReader(text)
                required = {"instrument_name", "trade_id", "side", "price", "size", "created_time"}
                if not required.issubset(set(reader.fieldnames or [])):
                    raise RuntimeError(f"Trade CSV missing required columns: {reader.fieldnames}")
                for row in reader:
                    total += 1
                    try:
                        ts = int(row["created_time"])
                        size = float(row["size"])
                        side = row["side"].strip().lower()
                    except Exception:
                        bad_rows += 1
                        continue
                    if prev_ts is not None:
                        if ts < prev_ts:
                            out_of_order += 1
                        elif ts == prev_ts:
                            same_ms_pairs += 1
                    prev_ts = ts
                    if ts < START_MS:
                        before += 1
                        continue
                    if ts >= END_MS:
                        after += 1
                        continue
                    inside += 1
                    if first is None:
                        first = ts
                    last = ts
                    minute_counts[(ts - START_MS) // 60000] += 1
                    side_counts[side] += 1
                    side_volume[side] += size
        result.update({
            "member": member, "archive_bytes": archive_path.stat().st_size,
            "total_rows_scanned": total, "rows_before_utc_window": before,
            "rows_in_utc_window": inside, "rows_at_or_after_end": after,
            "malformed_rows": bad_rows, "first_utc_ms_in_window": first,
            "first_utc_in_window": datetime.fromtimestamp(first / 1000, timezone.utc).isoformat() if first else None,
            "last_utc_ms_in_window": last,
            "last_utc_in_window": datetime.fromtimestamp(last / 1000, timezone.utc).isoformat() if last else None,
            "trade_minutes_with_events": len(minute_counts),
            "trade_minutes_without_events": UTC_MINUTES - len(minute_counts),
            "minute_bins_with_trade_count": dict(sorted(minute_counts.items())),
            "side_counts_as_archived": dict(side_counts),
            "side_volume_as_archived": dict(side_volume),
            "timestamp_out_of_order_transitions": out_of_order,
            "consecutive_same_millisecond_transitions": same_ms_pairs,
            "scope_note": "side values are reported as stored; aggressor-side interpretation is not assumed by this coverage audit."
        })
    finally:
        shutil.rmtree(cache, ignore_errors=True)
    return result


def audit_one_book_day(day: int):
    repo_path = f"raw/okx/orderbook_50/2026/10/BTC-USDT-SWAP.OK-2026-10-{day:02d}.csv.gz"
    cache = new_cache()
    try:
        archive_path = download(repo_path, cache)
        result = {"repo_path": repo_path, "archive_bytes": archive_path.stat().st_size}
        count = bad_rows = out_of_order_time = out_of_order_exch = 0
        duplicate_time = duplicate_exch = 0
        first_time = last_time = first_exch = last_exch = None
        prev_time = prev_exch = None
        max_gap_exch = 0
        gaps_gt_1s = gaps_gt_5s = gaps_gt_60s = 0
        offset_min = None
        offset_max = None
        offset_sample = []
        minute_bins = set()
        min_exch = max_exch = None
        with gzip.open(archive_path, "rt", encoding="utf-8-sig", errors="replace", newline="") as stream:
            reader = csv.DictReader(stream)
            fields = set(reader.fieldnames or [])
            if not {"timeMs", "exchTimeMs"}.issubset(fields):
                raise RuntimeError(f"Missing timeMs/exchTimeMs in {repo_path}: {reader.fieldnames[:8]}")
            for row in reader:
                count += 1
                try:
                    t = int(row["timeMs"])
                    e = int(row["exchTimeMs"])
                except Exception:
                    bad_rows += 1
                    continue
                if first_time is None:
                    first_time, first_exch = t, e
                last_time, last_exch = t, e
                minute_bins.add((e - START_MS) // 60000)
                min_exch = e if min_exch is None else min(min_exch, e)
                max_exch = e if max_exch is None else max(max_exch, e)
                offset = t - e
                offset_min = offset if offset_min is None else min(offset_min, offset)
                offset_max = offset if offset_max is None else max(offset_max, offset)
                if len(offset_sample) < 50000:
                    offset_sample.append(offset)
                elif count % 97 == 0:
                    offset_sample[(count // 97) % 50000] = offset
                if prev_time is not None:
                    if t < prev_time:
                        out_of_order_time += 1
                    elif t == prev_time:
                        duplicate_time += 1
                if prev_exch is not None:
                    if e < prev_exch:
                        out_of_order_exch += 1
                    elif e == prev_exch:
                        duplicate_exch += 1
                    else:
                        gap = e - prev_exch
                        max_gap_exch = max(max_gap_exch, gap)
                        gaps_gt_1s += gap > 1000
                        gaps_gt_5s += gap > 5000
                        gaps_gt_60s += gap > 60000
                prev_time, prev_exch = t, e
        result.update({
            "rows": count, "malformed_timestamp_rows": bad_rows,
            "first_timeMs": first_time, "last_timeMs": last_time,
            "first_exchTimeMs": first_exch, "last_exchTimeMs": last_exch,
            "min_exchTimeMs": min_exch, "max_exchTimeMs": max_exch,
            "first_exchTime_utc": datetime.fromtimestamp(first_exch / 1000, timezone.utc).isoformat() if first_exch else None,
            "last_exchTime_utc": datetime.fromtimestamp(last_exch / 1000, timezone.utc).isoformat() if last_exch else None,
            "timeMs_out_of_order_transitions": out_of_order_time,
            "exchTimeMs_out_of_order_transitions": out_of_order_exch,
            "timeMs_equal_adjacent_transitions": duplicate_time,
            "exchTimeMs_equal_adjacent_transitions": duplicate_exch,
            "max_positive_exchTime_gap_ms": max_gap_exch,
            "exchTime_gaps_over_1s": gaps_gt_1s,
            "exchTime_gaps_over_5s": gaps_gt_5s,
            "exchTime_gaps_over_60s": gaps_gt_60s,
            "timeMs_minus_exchTimeMs_ms": {
                "min": offset_min, "max": offset_max,
                "median_sample": statistics.median(offset_sample) if offset_sample else None,
                "sample_size": len(offset_sample),
            },
            "exchange_timestamp_minutes_with_records": len(minute_bins),
            "exchange_timestamp_minutes_without_records": 1440 - len(minute_bins),
        })
        return result
    finally:
        shutil.rmtree(cache, ignore_errors=True)


def main():
    report = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "instrument": "BTC-USDT-SWAP",
        "window_start_utc": "2026-10-01T00:00:00Z",
        "window_end_exclusive_utc": "2026-11-01T00:00:00Z",
        "method": "Streaming audit of the monthly trades ZIP and all 31 daily 50-level book files. Downloads and parses one archive at a time; no full-month data is loaded into memory.",
        "trades": None,
        "orderbook_50_daily": [],
        "errors": [],
    }
    try:
        print("AUDIT trades: downloading and streaming monthly ZIP")
        report["trades"] = audit_trades()
        print(f"TRADES rows in UTC window: {report['trades']['rows_in_utc_window']:,}")
    except Exception as exc:
        report["errors"].append({"dataset": "trades", "error": f"{type(exc).__name__}: {exc}"})
        print(f"ERROR trades: {exc}")
    for day in range(1, 32):
        try:
            print(f"AUDIT orderbook_50 day={day:02d}")
            result = audit_one_book_day(day)
            report["orderbook_50_daily"].append(result)
            print(f"BOOK day={day:02d} rows={result['rows']:,} max_gap_ms={result['max_positive_exchTime_gap_ms']}")
        except Exception as exc:
            report["errors"].append({"dataset": "orderbook_50", "day": day,
                                     "error": f"{type(exc).__name__}: {exc}"})
            print(f"ERROR orderbook_50 day={day:02d}: {exc}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({
        "output": str(OUT),
        "trade_rows_in_window": (report["trades"] or {}).get("rows_in_utc_window"),
        "book_days_processed": len(report["orderbook_50_daily"]),
        "errors": report["errors"],
    }, indent=2))
    if report["errors"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
