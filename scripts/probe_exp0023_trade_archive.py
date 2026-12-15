#!/usr/bin/env python3
"""Inspect the exact raw OKX trade archive schema before volume-profile parsing."""
import gzip, json, zipfile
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
                magic=raw.read(2)
                raw.seek(0)
                stream=gzip.GzipFile(fileobj=raw) if magic==b"\x1f\x8b" else raw
                line=stream.readline()
                member["gzip_member"]=magic==b"\x1f\x8b"
                member["first_line_prefix"]=line[:1000].decode("utf-8","replace")
                try:
                    obj=json.loads(line)
                    member["first_record_type"]=type(obj).__name__
                    if isinstance(obj,dict):
                        member["first_record_keys"]=sorted(obj.keys())
                        member["first_record_value_types"]={k:type(v).__name__ for k,v in obj.items()}
                        member["first_record_sample"]=obj
                    elif isinstance(obj,list):
                        member["first_record_length"]=len(obj)
                        member["first_record_sample"]=obj[:20]
                except Exception as e:
                    member["json_parse_error"]=repr(e)
            report["members"].append(member)
    print(json.dumps(report,indent=2),flush=True)

if __name__=="__main__": main()
