from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import sys
import tarfile
import time
import zipfile
from datetime import date, datetime, time as dtime, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import requests
from huggingface_hub import HfApi

BASE_URL = "https://www.okx.com"
ENDPOINT = "/api/v5/public/market-data-history"
REPO_ID = os.getenv("HF_DATASET_REPO", "ndeda/btc-okx-market-data")
INSTRUMENT_FAMILY = "BTC-USDT"
INSTRUMENT_TYPE = "SWAP"

MODULES = {
    1: ("trades", "monthly", "Asia/Shanghai"),
    2: ("candles_1m", "monthly", "Asia/Shanghai"),
    3: ("funding", "monthly", "Asia/Shanghai"),
    4: ("orderbook_400", "daily", "UTC"),
    5: ("orderbook_5000", "daily", "UTC"),
    6: ("orderbook_50", "daily", "UTC"),
    11: ("borrowing_rate", "daily", "Asia/Shanghai"),
}

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "btc-okx-market-data-collector/0.1"})


def ms(dt: datetime) -> str:
    return str(int(dt.timestamp() * 1000))


def period_chunks(start: date, end: date, aggregation: str):
    """Yield inclusive date chunks within OKX's current query window."""
    cursor = start
    max_days = 10  # OKX archive API caps daily windows at 10 days.
    while cursor <= end:
        if aggregation == "daily":
            stop = min(end, cursor + timedelta(days=max_days - 1))
        else:
            # Up to 10 calendar months, inclusive.
            month_index = cursor.year * 12 + cursor.month - 1 + 9
            last_month = date(month_index // 12, month_index % 12 + 1, 1)
            next_month = date(last_month.year + (last_month.month == 12), 1 if last_month.month == 12 else last_month.month + 1, 1)
            stop = min(end, next_month - timedelta(days=1))
        yield cursor, stop
        cursor = stop + timedelta(days=1)


def boundaries(start: date, end: date, tz_name: str) -> tuple[str, str]:
    tz = timezone.utc if tz_name == "UTC" else ZoneInfo(tz_name)
    begin_dt = datetime.combine(start, dtime.min, tzinfo=tz)
    end_dt = datetime.combine(end, dtime.max, tzinfo=tz)
    return ms(begin_dt), ms(end_dt)


def request_listing(module: int, start: date, end: date) -> dict[str, Any]:
    label, aggregation, tz_name = MODULES[module]
    begin, finish = boundaries(start, end, tz_name)
    params = {
        "module": str(module),
        "instType": "SPOT" if module == 11 else INSTRUMENT_TYPE,
        "dateAggrType": aggregation,
        "begin": begin,
        "end": finish,
    }
    if module == 11:
        # Borrowing-rate archive module is a spot-margin currency dataset.
        params["instIdList"] = "ANY"
    else:
        params["instFamilyList"] = INSTRUMENT_FAMILY
    if module == 3 and aggregation == "daily":
        raise ValueError("Funding module requires monthly aggregation for a specific SWAP family.")
    last_error = None
    for attempt in range(5):
        try:
            response = SESSION.get(BASE_URL + ENDPOINT, params=params, timeout=(20, 90))
            response.raise_for_status()
            payload = response.json()
            if payload.get("code") != "0":
                raise RuntimeError(f"OKX API error {payload.get('code')}: {payload.get('msg')}")
            return {"params": params, "payload": payload}
        except Exception as exc:
            last_error = exc
            time.sleep(min(2 ** attempt, 20))
    raise RuntimeError(f"Archive listing failed for module {module} {start}..{end}: {last_error}")


def find_file_records(value: Any) -> list[dict[str, Any]]:
    """Find archive links in nested objects and JSON-encoded details fields."""
    link_keys = ("fileHref", "fileUrl", "downloadUrl", "download_url", "file_url", "href", "url")
    found: list[dict[str, Any]] = []

    def walk(node: Any) -> None:
        if isinstance(node, str):
            stripped = node.strip()
            if stripped.startswith(("{", "[")):
                try:
                    walk(json.loads(stripped))
                except (ValueError, TypeError):
                    pass
            return
        if isinstance(node, dict):
            if any(node.get(key) for key in link_keys):
                found.append(node)
            for child in node.values():
                walk(child)
        elif isinstance(node, list):
            for child in node:
                walk(child)

    walk(value)
    unique = {}
    for item in found:
        url = next((item.get(key) for key in link_keys if item.get(key)), None)
        if url:
            unique[str(url)] = item
    return list(unique.values())


def safe_name(record: dict[str, Any], module: int, index: int) -> str:
    name = record.get("fileName") or record.get("filename") or record.get("name")
    if name:
        name = Path(str(name).split("?")[0]).name
        if module == 6 and name.endswith(".csv.gz"):
            timestamp = record.get("dateTs") or record.get("dataTs") or record.get("timestamp")
            if timestamp:
                file_date = datetime.fromtimestamp(int(timestamp) / 1000, timezone.utc).strftime("%Y-%m-%d")
                name = name[:-7] + f"-{file_date}.csv.gz"
        return name
    url = record.get("fileHref") or record.get("fileUrl") or record.get("downloadUrl") or record.get("download_url") or record.get("file_url") or record.get("href") or record.get("url") or record.get("download_url") or record.get("file_url") or record.get("href") or record.get("url") or record.get("download_url") or record.get("file_url") or record.get("href") or record.get("url") or ""
    tail = Path(url.split("?")[0]).name
    return tail or f"archive_{module}_{index:04d}.zip"


def download_file(url: str, destination: Path) -> tuple[int, str]:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp = destination.with_suffix(destination.suffix + ".part")
    h = hashlib.sha256()
    size = 0
    with SESSION.get(url, stream=True, timeout=(30, 300)) as response:
        response.raise_for_status()
        with temp.open("wb") as out:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    out.write(chunk)
                    h.update(chunk)
                    size += len(chunk)
    if size == 0:
        temp.unlink(missing_ok=True)
        raise RuntimeError(f"Downloaded empty archive: {url}")
    temp.replace(destination)
    with destination.open("rb") as source:
        magic = source.read(4)
    if magic.startswith(b"PK"):
        with zipfile.ZipFile(destination) as zf:
            bad = zf.testzip()
            if bad:
                raise RuntimeError(f"Corrupt ZIP member {bad} in {destination}")
            if not zf.namelist():
                raise RuntimeError(f"ZIP has no members: {destination}")
    elif magic.startswith(bytes.fromhex("1f8b")):
        if destination.name.lower().endswith(".tar.gz"):
            with tarfile.open(destination, mode="r:gz") as archive:
                if not archive.getmembers():
                    raise RuntimeError(f"TAR.GZ has no members: {destination}")
        else:
            # Validate the gzip stream header and first decompressed bytes;
            # preserve the original compressed CSV archive unchanged.
            with gzip.open(destination, "rb") as compressed:
                if not compressed.read(1):
                    raise RuntimeError(f"GZIP archive has no decompressed content: {destination}")
    else:
        destination.unlink(missing_ok=True)
        raise RuntimeError(f"Unsupported archive format (magic={magic.hex()}): {destination}")
    return size, h.hexdigest()


def sanitize_public_metadata(value: Any) -> Any:
    """Remove signed archive URLs and credentials from persisted audit metadata."""
    if isinstance(value, dict):
        cleaned = {}
        for key, child in value.items():
            key_lower = str(key).lower()
            if key_lower in {"filehref", "fileurl", "downloadurl", "download_url", "file_url", "href", "url"}:
                cleaned[key] = "[REDACTED_SIGNED_DOWNLOAD_URL]"
            elif "token" in key_lower or "authorization" in key_lower or "signature" in key_lower:
                cleaned[key] = "[REDACTED]"
            else:
                cleaned[key] = sanitize_public_metadata(child)
        return cleaned
    if isinstance(value, list):
        return [sanitize_public_metadata(item) for item in value]
    if isinstance(value, str) and value.startswith(("http://", "https://")):
        return "[REDACTED_URL]"
    return value


def upload_file(api: HfApi, path: Path, path_in_repo: str, dry_run: bool):
    if dry_run:
        print(f"DRY RUN upload: {path} -> {REPO_ID}/{path_in_repo}")
        return
    last_error = None
    for attempt in range(5):
        try:
            api.upload_file(
                path_or_fileobj=str(path),
                path_in_repo=path_in_repo,
                repo_id=REPO_ID,
                repo_type="dataset",
                commit_message=f"Add OKX raw archive {path.name}",
            )
            if not api.file_exists(repo_id=REPO_ID, repo_type="dataset", filename=path_in_repo):
                raise RuntimeError(f"Hugging Face upload returned without remote file verification: {path_in_repo}")
            print(f"HF_UPLOAD_VERIFIED={path_in_repo}")
            return
        except Exception as exc:
            last_error = exc
            if attempt < 4:
                delay = min(5 * (2 ** attempt), 60)
                print(f"Hugging Face upload/verification attempt {attempt + 1} failed; retrying in {delay}s: {type(exc).__name__}")
                time.sleep(delay)
    raise RuntimeError(f"Hugging Face upload failed after retries for {path_in_repo}: {last_error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", required=True, help="Inclusive YYYY-MM-DD")
    parser.add_argument("--end", required=True, help="Inclusive YYYY-MM-DD")
    parser.add_argument("--modules", default="1,2,3,4,5,6,11")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--audit-only", action="store_true", help="Query and save archive listings without downloading archives or requiring HF_TOKEN")
    args = parser.parse_args()

    start, end = date.fromisoformat(args.start), date.fromisoformat(args.end)
    if end < start:
        parser.error("--end must be on or after --start")
    modules = [int(x.strip()) for x in args.modules.split(",") if x.strip()]
    unknown = sorted(set(modules) - set(MODULES))
    if unknown:
        parser.error(f"Unsupported module(s): {unknown}; supported: {sorted(MODULES)}")

    token = os.getenv("HF_TOKEN")
    if not args.dry_run and not args.audit_only and not token:
        parser.error("HF_TOKEN is required for download-and-upload mode. Set it as a GitHub Actions secret.")
    api = HfApi(token=token) if token else None

    run_id = os.getenv("GITHUB_RUN_ID", datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    work = Path("work") / run_id
    work.mkdir(parents=True, exist_ok=True)
    manifest = {
        "run_id": run_id,
        "repo_id": REPO_ID,
        "instrument": "BTC-USDT-SWAP",
        "source": BASE_URL + ENDPOINT,
        "requested_start": args.start,
        "requested_end": args.end,
        "modules_requested": modules,
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "files": [],
        "missing_or_empty": [],
        "errors": [],
    }

    for module in modules:
        label, aggregation, tz_name = MODULES[module]
        for chunk_start, chunk_end in period_chunks(start, end, aggregation):
            print(f"Listing module={module} ({label}) {chunk_start}..{chunk_end} aggregation={aggregation}")
            try:
                result = request_listing(module, chunk_start, chunk_end)
                payload = result["payload"]
                listing_path = work / f"listing_module_{module}_{chunk_start}_{chunk_end}.json"
                listing_path.write_text(json.dumps(sanitize_public_metadata(result), indent=2), encoding="utf-8")
                records = find_file_records(payload)
                if args.audit_only:
                    manifest["files"].extend([{
                        "module": module, "category": label,
                        "requested_start": str(chunk_start), "requested_end": str(chunk_end),
                        "record_metadata": sanitize_public_metadata(record), "status": "listed_not_downloaded"
                    } for record in records])
                    print(f"Audit-only: found {len(records)} archive link record(s).")
                    continue
                if not records:
                    entry = {"module": module, "category": label, "start": str(chunk_start),
                             "end": str(chunk_end), "status": "no_archive_links",
                             "api_data_count": len(payload.get("data", []))}
                    manifest["missing_or_empty"].append(entry)
                    print("No archive download links returned for this request.")
                    continue

                for idx, record in enumerate(records, 1):
                    url = record.get("fileHref") or record.get("fileUrl") or record.get("downloadUrl") or record.get("download_url") or record.get("file_url") or record.get("href") or record.get("url")
                    filename = safe_name(record, module, idx)
                    in_repo = f"raw/okx/{label}/{chunk_start.year}/{chunk_start.month:02d}/{filename}"
                    # Resume safely: files already present in the target dataset are
                    # not downloaded or uploaded again on a subsequent workflow run.
                    if not args.dry_run and api.file_exists(repo_id=REPO_ID, repo_type="dataset", filename=in_repo):
                        manifest["files"].append({
                            "module": module, "category": label,
                            "requested_start": str(chunk_start), "requested_end": str(chunk_end),
                            "filename": filename, "repo_path": in_repo,
                            "status": "already_present_verified",
                        })
                        print(f"HF_ALREADY_PRESENT_SKIP={in_repo}")
                        continue
                    archive_path = work / "downloads" / str(module) / filename
                    try:
                        size, sha256 = download_file(url, archive_path)
                        upload_file(api, archive_path, in_repo, args.dry_run)
                        manifest["files"].append({
                            "module": module, "category": label,
                            "requested_start": str(chunk_start), "requested_end": str(chunk_end),
                            "filename": filename, "repo_path": in_repo, "bytes": size,
                            "sha256": sha256, "source_url": "[REDACTED_SIGNED_DOWNLOAD_URL]",
                            "record_metadata": sanitize_public_metadata({k: v for k, v in record.items() if k not in ("fileHref", "fileUrl", "downloadUrl", "download_url", "file_url", "href", "url")}),
                            "status": "downloaded_and_uploaded" if not args.dry_run else "dry_run_downloaded",
                        })
                        print(f"Downloaded {filename} ({size:,} bytes); destination={in_repo}")
                    except Exception as exc:
                        manifest["errors"].append({"module": module, "filename": filename, "error": str(exc)})
                        print(f"ERROR {filename}: {exc}", file=sys.stderr)
                    finally:
                        archive_path.unlink(missing_ok=True)
                # Keep listing response locally in this run and upload for audit.
                listing_repo_path = f"audit/listings/module_{module}/{chunk_start}_{chunk_end}.json"
                if not args.audit_only:
                    if args.dry_run or not api.file_exists(repo_id=REPO_ID, repo_type="dataset", filename=listing_repo_path):
                        upload_file(api, listing_path, listing_repo_path, args.dry_run)
                    else:
                        print(f"HF_LISTING_ALREADY_PRESENT_SKIP={listing_repo_path}")
                time.sleep(0.5)
            except Exception as exc:
                manifest["errors"].append({"module": module, "start": str(chunk_start),
                                           "end": str(chunk_end), "error": str(exc)})
                print(f"ERROR listing module {module}: {exc}", file=sys.stderr)

    manifest["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
    manifest_path = work / "collection_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    report_path = work / "collection_summary.md"
    report_path.write_text(
        "# Collection run summary\n\n"
        f"- Run: {run_id}\n- Instrument: BTC-USDT-SWAP\n"
        f"- Requested dates: {args.start} through {args.end}\n"
        f"- Modules: {modules}\n- Files processed: {len(manifest['files'])}\n"
        f"- Missing/empty listings: {len(manifest['missing_or_empty'])}\n"
        f"- Errors: {len(manifest['errors'])}\n\n"
        "See collection_manifest.json for per-file metadata, checksums, coverage and errors.\n",
        encoding="utf-8",
    )
    if not args.audit_only:
        upload_file(api, manifest_path, f"audit/runs/{run_id}/collection_manifest.json", args.dry_run)
        upload_file(api, report_path, f"audit/runs/{run_id}/collection_summary.md", args.dry_run)

    print(json.dumps({
        "run_id": run_id, "files_processed": len(manifest["files"]),
        "missing_or_empty": len(manifest["missing_or_empty"]),
        "errors": len(manifest["errors"]),
        "manifest": f"audit/runs/{run_id}/collection_manifest.json",
    }, indent=2))
    if manifest["errors"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
