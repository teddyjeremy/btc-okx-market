from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import sys
import time
from datetime import date, datetime, time as dt_time, timedelta, timezone
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq
import requests
from huggingface_hub import HfApi

BASE = "https://www.okx.com"
REPO_ID = os.getenv("HF_DATASET_REPO", "ndeda/btc-okx-market-data")
INSTRUMENT = "BTC-USDT-SWAP"
FAMILY = "BTC-USDT"
START_FIXED = date(2026, 10, 1)
END_FIXED = date(2026, 10, 31)
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "btc-okx-rest-history-collector/1.0"})
REQUEST_PAUSE = 0.55  # Stay below OKX's 5 requests / 2 seconds per IP limit.

class InvalidTimeRange(Exception):
    """OKX rejected a historical interval; retrying the same interval cannot help."""


# Every series is collected independently at the requested UTC interval.
RUBIK = {
    "open_interest_history": ("/api/v5/rubik/stat/contracts/open-interest-history", {"instId": INSTRUMENT}),
    "contracts_open_interest_volume": ("/api/v5/rubik/stat/contracts/open-interest-volume", {"ccy": "BTC"}),
    "taker_volume_contracts": ("/api/v5/rubik/stat/taker-volume", {"ccy": "BTC", "instType": "CONTRACTS"}),
    "taker_volume_contract_specific": ("/api/v5/rubik/stat/taker-volume-contract", {"instId": INSTRUMENT, "unit": "1"}),
    "long_short_currency": ("/api/v5/rubik/stat/contracts/long-short-account-ratio", {"ccy": "BTC"}),
    "long_short_contract_accounts": ("/api/v5/rubik/stat/contracts/long-short-account-ratio-contract", {"instId": INSTRUMENT}),
    "top_trader_account_ratio": ("/api/v5/rubik/stat/contracts/long-short-account-ratio-contract-top-trader", {"instId": INSTRUMENT}),
    "top_trader_position_ratio": ("/api/v5/rubik/stat/contracts/long-short-position-ratio-contract-top-trader", {"instId": INSTRUMENT}),
}

PRICE = {
    "mark_price_1m": ("/api/v5/market/history-mark-price-candles", {"instId": INSTRUMENT, "bar": "1m"}, "candle"),
    "index_price_1m": ("/api/v5/market/history-index-candles", {"instId": FAMILY, "bar": "1m"}, "candle"),
}


def to_ms(d: date, end: bool = False) -> int:
    dt = datetime.combine(d, dt_time.max if end else dt_time.min, tzinfo=timezone.utc)
    return int(dt.timestamp() * 1000)


def utc_day_chunks(start: date, end: date):
    cur = start
    while cur <= end:
        yield cur
        cur += timedelta(days=1)


def request_json(path: str, params: dict[str, str]) -> dict[str, Any]:
    last_error: Exception | None = None
    for attempt in range(7):
        try:
            response = SESSION.get(BASE + path, params=params, timeout=(20, 90))
            if response.status_code == 429:
                raise RuntimeError(f"HTTP 429 rate limit: {response.text[:500]}")
            response.raise_for_status()
            payload = response.json()
            if payload.get("code") != "0":
                code = str(payload.get("code"))
                message = str(payload.get("msg"))
                if code == "50030":
                    raise InvalidTimeRange(f"OKX code={code} msg={message}")
                raise RuntimeError(f"OKX code={code} msg={message}")
            time.sleep(REQUEST_PAUSE)
            return payload
        except InvalidTimeRange:
            raise
        except Exception as exc:
            last_error = exc
            if attempt < 6:
                delay = min((3 if "50011" in str(exc) or "429" in str(exc) else 1) * (2 ** attempt), 60)
                print(f"Request retry {attempt + 1}/6 in {delay}s: {type(exc).__name__}: {exc}", flush=True)
                time.sleep(delay)
    raise RuntimeError(f"OKX request failed after retries: {last_error}")


def record_ts(row: Any) -> int | None:
    if isinstance(row, list) and row:
        try:
            return int(row[0])
        except (TypeError, ValueError):
            return None
    if isinstance(row, dict):
        for key in ("ts", "timestamp", "time"):
            if row.get(key) not in (None, ""):
                try:
                    return int(row[key])
                except (TypeError, ValueError):
                    pass
    return None


def fetch_rubik(name: str, path: str, base_params: dict[str, str], period: str, day: date) -> list[Any]:
    begin, end = to_ms(day), to_ms(day, True)
    # OKX treats Rubik begin/end as exclusive boundaries. Move the query
    # boundaries just outside the UTC day so observations timestamped exactly
    # at 00:00:00 (notably 1Dutc) and the first hourly bucket are not excluded.
    # Filter the response back to the requested UTC day to prevent overlap.
    params = dict(base_params, period=period, begin=str(begin - 1), end=str(end + 1), limit="100")
    payload = request_json(path, params)
    rows = payload.get("data", [])
    rows = [
        row for row in rows
        if (record_ts(row) is not None and begin <= record_ts(row) <= end)
    ]
    # One UTC day contains at most 24 hourly or one daily observation. If OKX
    # unexpectedly returns a full page, fail rather than silently truncate it.
    if len(rows) >= 100:
        raise RuntimeError(f"{name} {period} {day}: page reached 100-row limit; pagination required")
    return rows


def fetch_candles(name: str, path: str, base_params: dict[str, str], day: date) -> list[Any]:
    begin, end = to_ms(day), to_ms(day, True)
    cursor = end + 1
    collected: list[Any] = []
    seen: set[int] = set()
    for page in range(100):
        params = dict(base_params, after=str(cursor), limit="100")
        payload = request_json(path, params)
        rows = payload.get("data", [])
        if not rows:
            break
        valid = []
        for row in rows:
            ts = record_ts(row)
            if ts is not None and begin <= ts <= end and ts not in seen:
                valid.append((ts, row))
                seen.add(ts)
        collected.extend(row for _, row in valid)
        timestamps = [record_ts(row) for row in rows]
        timestamps = [ts for ts in timestamps if ts is not None]
        if not timestamps:
            raise RuntimeError(f"{name} {day}: response has no usable timestamps")
        oldest = min(timestamps)
        if oldest <= begin or len(rows) < 100:
            break
        if oldest >= cursor:
            raise RuntimeError(f"{name} {day}: pagination cursor did not move backwards")
        cursor = oldest
    else:
        raise RuntimeError(f"{name} {day}: exceeded 100 pagination pages")
    return collected


def normalize_rows(name: str, rows: list[Any]) -> list[dict[str, Any]]:
    dataset = name
    for suffix in ("_1Dutc", "_1H", "_1D", "_1m"):
        if dataset.endswith(suffix):
            dataset = dataset[:-len(suffix)]
            break
    rubik_fields = {
        "open_interest_history": ["ts", "oi_contracts", "oi_ccy", "oi_usd"],
        "contracts_open_interest_volume": ["ts", "oi_usd", "volume_usd"],
        "taker_volume_contracts": ["ts", "sell_volume", "buy_volume"],
        "taker_volume_contract_specific": ["ts", "sell_volume", "buy_volume"],
        "long_short_currency": ["ts", "long_short_ratio"],
        "long_short_contract_accounts": ["ts", "long_short_account_ratio"],
        "top_trader_account_ratio": ["ts", "top_trader_long_short_account_ratio"],
        "top_trader_position_ratio": ["ts", "top_trader_long_short_position_ratio"],
    }
    if name.endswith("_1m") and rows and isinstance(rows[0], list):
        fields = ["ts", "open", "high", "low", "close", "confirm"]
        return [{fields[i]: value for i, value in enumerate(row[:len(fields)])} for row in rows]
    normalized = []
    for row in rows:
        if isinstance(row, dict):
            normalized.append(row)
        elif isinstance(row, list):
            fields = rubik_fields.get(dataset, [])
            if fields:
                normalized.append({fields[i]: value for i, value in enumerate(row[:len(fields)])})
            else:
                item = {"ts": row[0] if row else None}
                for index, value in enumerate(row[1:], start=1):
                    item[f"value_{index}"] = value
                normalized.append(item)
        else:
            normalized.append({"raw_value": row})
    return normalized


def upload(api: HfApi, local: Path, remote: str, dry_run: bool) -> dict[str, Any]:
    digest = hashlib.sha256(local.read_bytes()).hexdigest()
    size = local.stat().st_size
    if dry_run:
        print(f"DRY_RUN_UPLOAD {remote} bytes={size} sha256={digest}")
        return {"path": remote, "bytes": size, "sha256": digest, "status": "dry_run"}
    # Always refresh an existing path. Previous runs may have uploaded empty
    # or incomplete partial files; skipping by path alone silently preserves
    # stale data and makes later manifests appear to describe fresh collection.
    existed = api.file_exists(repo_id=REPO_ID, repo_type="dataset", filename=remote)
    last_error = None
    for attempt in range(6):
        try:
            api.upload_file(path_or_fileobj=str(local), path_in_repo=remote, repo_id=REPO_ID,
                            repo_type="dataset", commit_message=f"Add OKX October REST data {local.name}")
            if not api.file_exists(repo_id=REPO_ID, repo_type="dataset", filename=remote):
                raise RuntimeError(f"Remote verification failed for {remote}")
            print(f"HF_UPLOAD_VERIFIED {remote}" if not existed else f"HF_REPLACE_VERIFIED {remote}")
            return {"path": remote, "bytes": size, "sha256": digest, "status": "uploaded_verified" if not existed else "replaced_verified"}
        except Exception as exc:
            last_error = exc
            if attempt < 5:
                delay = min(10 * (2 ** attempt), 300)
                print(f"HF upload retry {attempt + 1}/5 in {delay}s: {type(exc).__name__}: {exc}", flush=True)
                time.sleep(delay)
    raise RuntimeError(f"Upload failed for {remote}: {last_error}")


def quarantine_previously_uploaded_partial_oi(api: HfApi | None, work: Path, dry_run: bool) -> None:
    """Remove known incomplete hourly OI files from canonical complete-data paths.

    The next run re-fetches these rows and stores them under the explicit partial/
    namespace. The old files must not imply complete October coverage.
    """
    if dry_run or api is None:
        return
    paths = [
        "raw/okx/rest/open_interest_history_1H/2026/10/october_2026.jsonl.gz",
        "normalized/okx/rest/open_interest_history_1H/2026/10/october_2026.parquet",
        "raw/okx/rest/open_interest_history_1D/2026/10/october_2026.jsonl.gz",
        "normalized/okx/rest/open_interest_history_1D/2026/10/october_2026.parquet",
        "raw/okx/rest/partial/open_interest_history_1Dutc/2026/10/october_2026.jsonl.gz",
        "normalized/okx/rest/partial/open_interest_history_1Dutc/2026/10/october_2026.parquet",
        "raw/okx/rest/partial/taker_volume_contract_specific_1Dutc/2026/10/october_2026.jsonl.gz",
        "normalized/okx/rest/partial/taker_volume_contract_specific_1Dutc/2026/10/october_2026.parquet",
        "raw/okx/rest/partial/long_short_contract_accounts_1Dutc/2026/10/october_2026.jsonl.gz",
        "normalized/okx/rest/partial/long_short_contract_accounts_1Dutc/2026/10/october_2026.parquet",
        "raw/okx/rest/partial/top_trader_account_ratio_1Dutc/2026/10/october_2026.jsonl.gz",
        "normalized/okx/rest/partial/top_trader_account_ratio_1Dutc/2026/10/october_2026.parquet",
        "raw/okx/rest/partial/top_trader_position_ratio_1Dutc/2026/10/october_2026.jsonl.gz",
        "normalized/okx/rest/partial/top_trader_position_ratio_1Dutc/2026/10/october_2026.parquet",
    ]
    for remote in paths:
        if api.file_exists(repo_id=REPO_ID, repo_type="dataset", filename=remote):
            api.delete_file(
                path_in_repo=remote, repo_id=REPO_ID, repo_type="dataset",
                commit_message="Remove incomplete hourly OI file from complete-data path",
            )
            print(f"HF_INCOMPLETE_CANONICAL_FILE_REMOVED={remote}", flush=True)



def main() -> None:
    parser = argparse.ArgumentParser(description="Collect October 2026 OKX historical REST statistics.")
    parser.add_argument("--start", default="2026-10-01")
    parser.add_argument("--end", default="2026-10-31")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    start, end = date.fromisoformat(args.start), date.fromisoformat(args.end)
    if start != START_FIXED or end != END_FIXED:
        parser.error("This project run is fixed to 2026-10-01 through 2026-10-31 UTC.")
    token = os.getenv("HF_TOKEN")
    if not args.dry_run and not token:
        parser.error("HF_TOKEN is required.")
    api = HfApi(token=token) if token else None

    run_id = os.getenv("GITHUB_RUN_ID", datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    work = Path("work") / f"rest-{run_id}"
    work.mkdir(parents=True, exist_ok=True)
    quarantine_previously_uploaded_partial_oi(api, work, args.dry_run)
    manifest: dict[str, Any] = {
        "run_id": run_id, "instrument": INSTRUMENT,
        "period_utc": {"start": "2026-10-01T00:00:00Z", "end": "2026-10-31T23:59:59.999Z"},
        "source": "OKX public REST / Rubik historical statistics",
        "datasets": [], "errors": [],
        "coverage_policy": "Only returned observations are stored; missing timestamps are reported, never synthesized.",
    }

    tasks: list[tuple[str, str, dict[str, str], str, str]] = []
    # Hourly Rubik history is capped at 1,440 observations for instrument-level
    # endpoints. At the time of this October run, only the later part of October
    # can remain inside that rolling window. Currency-level endpoints such as
    # contracts OI/volume and taker volume reject October 1H with 50030; collect
    # those at 1D only. Daily October history remains within their longer window.
    daily_only = {"contracts_open_interest_volume", "taker_volume_contracts", "long_short_currency"}
    for name, (path, params) in RUBIK.items():
        daily_period = "1D" if name in daily_only else "1Dutc"
        periods = (daily_period,) if name in daily_only else ("1H", daily_period)
        for period in periods:
            tasks.append((f"{name}_{period}", path, params, period, "rubik"))
    for name, (path, params, kind) in PRICE.items():
        tasks.append((name, path, params, "1m", kind))

    for name, path, params, period, kind in tasks:
        print(f"COLLECT_START {name}", flush=True)
        all_rows: list[Any] = []
        day_reports = []
        for day in utc_day_chunks(start, end):
            try:
                rows = fetch_candles(name, path, params, day) if kind == "candle" else fetch_rubik(name, path, params, period, day)
                all_rows.extend(rows)
                day_reports.append({"date": str(day), "rows": len(rows), "status": "ok" if rows else "empty"})
            except InvalidTimeRange as exc:
                day_reports.append({"date": str(day), "rows": 0, "status": "out_of_range", "error": str(exc)})
                print(f"DATASET_RANGE_UNAVAILABLE {name} {day}: {exc}", flush=True)
            except Exception as exc:
                manifest["errors"].append({"dataset": name, "date": str(day), "error": str(exc)})
                day_reports.append({"date": str(day), "rows": 0, "status": "error", "error": str(exc)})
                print(f"DATASET_DAY_ERROR {name} {day}: {exc}", file=sys.stderr, flush=True)

        # Deduplicate by timestamp while preserving original source rows.
        dedup: dict[int, Any] = {}
        untimed: list[Any] = []
        for row in all_rows:
            ts = record_ts(row)
            if ts is None:
                untimed.append(row)
            else:
                dedup[ts] = row
        ordered = [dedup[key] for key in sorted(dedup)] + untimed
        normalized = normalize_rows(name, ordered)
        dataset_dir = work / name
        dataset_dir.mkdir(parents=True, exist_ok=True)
        raw_path = dataset_dir / "october_2026.jsonl.gz"
        with gzip.open(raw_path, "wt", encoding="utf-8") as out:
            for row in ordered:
                out.write(json.dumps(row, separators=(",", ":"), ensure_ascii=False) + "\n")
        parquet_path = dataset_dir / "october_2026.parquet"
        if normalized:
            table = pa.Table.from_pylist(normalized)
            pq.write_table(table, parquet_path, compression="zstd")
        else:
            # Preserve a valid, typed empty table so the dataset's absence is explicit.
            table = pa.table({"ts": pa.array([], type=pa.string())})
            pq.write_table(table, parquet_path, compression="zstd")

        timestamps = [record_ts(row) for row in ordered]
        timestamps = [ts for ts in timestamps if ts is not None]
        expected = 31 * 24 if period == "1H" or period == "1m" else 31
        # Mark/index 1m series have 44,640 expected bars; Rubik 1H has 744.
        if period == "1m":
            expected = 31 * 24 * 60
        coverage = {
            "expected_rows_if_continuous": expected,
            "actual_unique_timestamp_rows": len(timestamps),
            "first_timestamp_ms": min(timestamps) if timestamps else None,
            "last_timestamp_ms": max(timestamps) if timestamps else None,
            "missing_vs_expected_count": max(0, expected - len(timestamps)),
            "coverage_is_complete": len(timestamps) == expected,
        }
        complete = len(timestamps) == expected and not any(x["status"] in ("error", "out_of_range") for x in day_reports)
        # Partial hourly history is retained but clearly segregated; it must not
        # masquerade as a complete October series in the canonical dataset path.
        partial = not complete
        remote_base = f"raw/okx/rest/{'partial/' if partial else ''}{name}/2026/10"
        normalized_base = f"normalized/okx/rest/{'partial/' if partial else ''}{name}/2026/10"
        files = []
        try:
            files.append(upload(api, raw_path, f"{remote_base}/october_2026.jsonl.gz", args.dry_run))
            files.append(upload(api, parquet_path, f"{normalized_base}/october_2026.parquet", args.dry_run))
        except Exception as exc:
            manifest["errors"].append({"dataset": name, "upload_error": str(exc)})
            print(f"DATASET_UPLOAD_ERROR {name}: {exc}", file=sys.stderr, flush=True)
        report = {
            "name": name, "endpoint": path, "params": params, "period": period,
            "rows": len(ordered), "status": "complete" if complete else ("partial_or_unavailable" if ordered else "unavailable"),
            "coverage": coverage, "days": day_reports, "files": files,
        }
        manifest["datasets"].append(report)
        print(f"COLLECT_DONE {name} rows={len(ordered)} coverage_complete={coverage['coverage_is_complete']}", flush=True)

    manifest["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
    manifest_path = work / "rest_collection_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    if not args.dry_run:
        try:
            upload(api, manifest_path, f"audit/rest-runs/{run_id}/rest_collection_manifest.json", False)
        except Exception as exc:
            manifest["errors"].append({"manifest_upload_error": str(exc)})
            manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
            print(f"MANIFEST_UPLOAD_ERROR {exc}", file=sys.stderr)
    print(json.dumps({
        "run_id": run_id,
        "datasets": len(manifest["datasets"]),
        "datasets_with_rows": sum(1 for x in manifest["datasets"] if x["rows"]),
        "datasets_empty": sum(1 for x in manifest["datasets"] if not x["rows"]),
        "errors": len(manifest["errors"]),
        "manifest": str(manifest_path),
    }, indent=2))
    failed = [item["name"] for item in manifest["datasets"] if not item["rows"]]
    partial = [item["name"] for item in manifest["datasets"] if item.get("status") != "complete"]
    print("PARTIAL_OR_UNAVAILABLE_DATASETS=" + ",".join(partial))
    if manifest["errors"] or failed:
        print("EMPTY_DATASETS=" + ",".join(failed), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
