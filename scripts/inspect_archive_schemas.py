from __future__ import annotations

import csv
import gzip
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from huggingface_hub import hf_hub_download

REPO = "ndeda/btc-okx-market-data"
OUT = Path("research-output/archive-schema-audit.json")
FILES = {
    "trades": "raw/okx/trades/2026/10/BTC-USDT-SWAP-trades-2026-10.zip",
    "orderbook_50_2026-10-01": "raw/okx/orderbook_50/2026/10/BTC-USDT-SWAP.OK-2026-10-01.csv.gz",
    "orderbook_400_2026-10-01": "raw/okx/orderbook_400/2026/10/BTC-USDT-SWAP.OK-2026-10-01.csv.gz",
    "orderbook_5000_2026-10-01": "raw/okx/orderbook_5000/2026/10/BTC-USDT-SWAP.OK-2026-10-01.csv.gz",
}
MAX_ROWS = 12


def sample_csv(stream):
    reader = csv.reader(stream)
    rows = []
    try:
        header = next(reader)
    except StopIteration:
        return [], []
    for row in reader:
        rows.append(row)
        if len(rows) >= MAX_ROWS:
            break
    return header, rows


def inspect_zip(path: Path):
    result = {"container": "zip", "members": []}
    with zipfile.ZipFile(path) as archive:
        bad_member = archive.testzip()
        result["zip_integrity"] = "ok" if bad_member is None else f"bad member: {bad_member}"
        for info in archive.infolist():
            item = {"name": info.filename, "compressed_bytes": info.compress_size,
                    "uncompressed_bytes": info.file_size}
            if not info.is_dir():
                try:
                    with archive.open(info) as raw:
                        import io
                        text = io.TextIOWrapper(raw, encoding="utf-8-sig", errors="replace", newline="")
                        header, rows = sample_csv(text)
                    item.update({"header": header, "sample_rows": rows})
                except Exception as exc:
                    item["sample_error"] = f"{type(exc).__name__}: {exc}"
            result["members"].append(item)
    return result


def inspect_gzip_csv(path: Path):
    result = {"container": "gzip"}
    with gzip.open(path, "rt", encoding="utf-8-sig", errors="replace", newline="") as stream:
        header, rows = sample_csv(stream)
    result.update({"header": header, "sample_rows": rows})
    return result


def timestamp_candidates(header):
    return [name for name in header if re.search(r"time|ts|timestamp|date", name, re.I)]


def main():
    report = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_repo": REPO,
        "purpose": "Schema reconnaissance only; samples first 12 data rows and does not claim full archive validation or monthly coverage.",
        "files": {},
        "errors": [],
    }
    for label, path_in_repo in FILES.items():
        try:
            local = Path(hf_hub_download(repo_id=REPO, repo_type="dataset", filename=path_in_repo))
            if path_in_repo.endswith(".zip"):
                inspected = inspect_zip(local)
            else:
                inspected = inspect_gzip_csv(local)
            headers = inspected.get("header", [])
            if not headers and inspected.get("members"):
                headers = next((m.get("header", []) for m in inspected["members"] if m.get("header")), [])
            inspected["timestamp_column_candidates"] = timestamp_candidates(headers)
            inspected["downloaded_bytes"] = local.stat().st_size
            inspected["repo_path"] = path_in_repo
            report["files"][label] = inspected
        except Exception as exc:
            report["errors"].append({"label": label, "repo_path": path_in_repo,
                                     "error": f"{type(exc).__name__}: {exc}"})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"output": str(OUT), "files_inspected": list(report["files"]),
                      "errors": report["errors"]}, indent=2))
    if report["errors"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
