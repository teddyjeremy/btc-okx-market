#!/usr/bin/env python3
"""Cross-check reconstructed 5000-level book top-50 against independent 50L archive."""
from __future__ import annotations
import argparse, csv, gzip, json
from pathlib import Path
import numpy as np
import pandas as pd
from huggingface_hub import hf_hub_download

REPO="ndeda/btc-okx-market-data"
LEVELS=[1,5,10,20,50]

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--depth5000",required=True)
    ap.add_argument("--date",required=True)
    ap.add_argument("--output",default="research-output/exp0010-parity")
    args=ap.parse_args()
    d5=pd.read_csv(args.depth5000)
    if d5.empty: raise ValueError("No reconstructed 5000-level snapshots")
    targets=sorted([(int(r.target_ms),int(r.event_id),int(r.target_offset_seconds))
                    for r in d5.itertuples()])
    target_i=0
    last_row=None
    last_ts=None
    matches=[]
    rel=f"raw/okx/orderbook_50/2026/10/BTC-USDT-SWAP.OK-{args.date}.csv.gz"
    local=hf_hub_download(repo_id=REPO,repo_type="dataset",filename=rel,token=None)
    def emit(target,row,ts):
        if row is None: return
        target_ms,event_id,offset=target
        def val(name):
            return float(row[index[name]]) if row[index[name]]!="" else np.nan
        bid=[(val(f"bid_{i}_px"),val(f"bid_{i}_qty")) for i in range(1,51)]
        ask=[(val(f"ask_{i}_px"),val(f"ask_{i}_qty")) for i in range(1,51)]
        bid=[x for x in bid if np.isfinite(x[0]) and np.isfinite(x[1])]
        ask=[x for x in ask if np.isfinite(x[0]) and np.isfinite(x[1])]
        if not bid or not ask: return
        mid=(bid[0][0]+ask[0][0])/2
        out={"event_id":event_id,"target_offset_seconds":offset,
             "target_ms":target_ms,"exch_time_ms_50":ts,
             "timestamp_gap_ms":target_ms-ts,"mid_50":mid,
             "best_bid_50":bid[0][0],"best_ask_50":ask[0][0],
             "spread_50_bps":(ask[0][0]-bid[0][0])/mid*10000}
        for n in LEVELS:
            out[f"bid_depth_{n}_50"]=sum(q for _,q in bid[:n])
            out[f"ask_depth_{n}_50"]=sum(q for _,q in ask[:n])
        matches.append(out)
    with gzip.open(local,"rt",encoding="utf-8",newline="") as f:
        reader=csv.reader(f)
        header=next(reader)
        index={name:i for i,name in enumerate(header)}
        required=["exchTimeMs"]+[f"{s}_{i}_{field}" for s in ("bid","ask") for i in range(1,51) for field in ("px","qty")]
        missing=[x for x in required if x not in index]
        if missing: raise ValueError(f"50-level schema missing fields: {missing[:10]}")
        for row in reader:
            ts=int(row[index["exchTimeMs"]])
            while target_i<len(targets) and targets[target_i][0]<ts:
                emit(targets[target_i],last_row,last_ts)
                target_i+=1
            last_row=row
            last_ts=ts
            while target_i<len(targets) and targets[target_i][0]<=ts:
                emit(targets[target_i],last_row,last_ts)
                target_i+=1
    while target_i<len(targets):
        emit(targets[target_i],last_row,last_ts)
        target_i+=1
    d50=pd.DataFrame(matches)
    joined=d5.merge(d50,on=["event_id","target_offset_seconds","target_ms"],how="left",validate="one_to_one")
    for col in ["mid","spread_bps"]:
        joined[f"{col}_difference_5000_minus_50"]=joined[f"{col}"]-joined[f"{col}_50"]
    for side in ["bid","ask"]:
        for n in LEVELS:
            a=joined[f"{side}_depth_levels_{n}"]
            b=joined[f"{side}_depth_{n}_50"]
            joined[f"{side}_depth_{n}_relative_difference"]=(a-b)/b.replace(0,np.nan)
    out=Path(args.output); out.mkdir(parents=True,exist_ok=True)
    joined.to_csv(out/f"depth50_parity_{args.date}.csv",index=False)
    cols=["mid_difference_5000_minus_50","spread_bps_difference_5000_minus_50"]+[f"{s}_depth_{n}_relative_difference" for s in ("bid","ask") for n in LEVELS]
    stats={}
    for c in cols:
        x=pd.to_numeric(joined[c],errors="coerce").dropna()
        stats[c]={"n":len(x),"median":float(x.median()) if len(x) else None,
                  "mean":float(x.mean()) if len(x) else None,
                  "p95_abs":float(x.abs().quantile(.95)) if len(x) else None}
    meta={"date":args.date,"source_5000":args.depth5000,"source_50_archive":rel,
          "archive_compressed_bytes":Path(local).stat().st_size,
          "5000_event_rows":len(d5),"50_level_matched_rows":len(d50),
          "timestamp_gap_ms":{"median":float(joined.timestamp_gap_ms.median()),
            "p95":float(joined.timestamp_gap_ms.quantile(.95)),
            "max":int(joined.timestamp_gap_ms.max())},
          "parity_statistics":stats,
          "caveats":["Compare only at the same target time using the latest 50L exchange timestamp at or before target.",
            "A 50-level archive may have different sampling cadence; timestamp gap is reported.",
            "The test checks top-of-book and cumulative quantities, not all 5000 levels.",
            "Book quantities remain native exchange units; no BTC conversion is assumed."]}
    (out/f"metadata_{args.date}.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps(meta,indent=2))
if __name__=="__main__": main()
