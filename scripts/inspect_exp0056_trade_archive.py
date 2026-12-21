#!/usr/bin/env python3
"""Inspect October source-0 trade archive structure without reading outcomes."""
import os, tempfile, zipfile
from pathlib import Path
from huggingface_hub import hf_hub_download

repo = "ndeda/btc-okx-market-data"
filename = "raw/okx/trades/2026/10/BTC-USDT-SWAP-trades-2026-10.zip"
token = os.getenv("HF_TOKEN")
if not token:
    raise RuntimeError("Missing HF_TOKEN")
with tempfile.TemporaryDirectory(prefix="exp0056-trade-schema-") as td:
    archive = hf_hub_download(repo_id=repo, repo_type="dataset", filename=filename,
                              token=token, cache_dir=td)
    with zipfile.ZipFile(archive) as zf:
        members = [x for x in zf.infolist() if not x.is_dir()]
        print("ZIP_MEMBERS", len(members), flush=True)
        for info in members[:30]:
            print("MEMBER", info.filename, "bytes", info.file_size, flush=True)
        if not members:
            raise RuntimeError("Trade archive contains no files")
        chosen = max(members, key=lambda x: x.file_size)
        with zf.open(chosen) as raw:
            head = raw.readline().decode("utf-8-sig", errors="replace").rstrip("\r\n")
            sample = raw.readline().decode("utf-8", errors="replace").rstrip("\r\n")
        print("TRADE_HEADER", head, flush=True)
        print("TRADE_SAMPLE", sample[:1200], flush=True)
