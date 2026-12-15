#!/usr/bin/env python3
"""Inspect the exact raw OKX trade archive schema before volume-profile parsing."""
import csv, gzip, json, io, zipfile
from pathlib import Path
from huggingface_hub import hf_hub_download

REPO="ndeda/btc-okx-market-data"
FILE="raw/okx/trades/2026/10/BTC-USDT-SWAP-trades-2026-10.zip"

def main():
    local=hf_hub_download(repo_id=REPO,repo_type="dataset",filename=FILE,token=None)
    report={"archive":FILE,"bytes":Path(local).stat().st_size,"members":[]}
    with zipfile.ZipFile(local) as z:
        for info in z.infolist():
            if info.is_dir(): continue
            member={"name":info.filename,"compressed_bytes":info.compress_size,"uncompressed_bytes":info.file_size}
            with z.open(info) as raw:
                magic=raw.read(2); raw.seek(0)
                stream=gzip.GzipFile(fileobj=raw) if magic==b"\x1f\x8b" else raw
                text=io.TextIOWrapper(stream,encoding="utf-8",newline="")
                reader=csv.DictReader(text)
                member["columns"]=reader.fieldnames
                first=next(reader,None)
                second=next(reader,None)
                member["first_data_row"]=first
                member["second_data_row"]=second
                member["gzip_member"]=magic==b"\x1f\x8b"
            report["members"].append(member)
    print(json.dumps(report,indent=2),flush=True)

if __name__=="__main__": main()
