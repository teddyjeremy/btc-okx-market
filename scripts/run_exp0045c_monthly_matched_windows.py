#!/usr/bin/env python3
"""Run targeted 5000-level L2 extraction for the frozen 97-pair EXP-0045C sample."""
from __future__ import annotations
import argparse, json, os, shutil, subprocess, sys
from pathlib import Path
import pandas as pd


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--samples",required=True)
    ap.add_argument("--output",required=True)
    ap.add_argument("--shard-index",type=int,required=True)
    ap.add_argument("--shard-count",type=int,default=3)
    args=ap.parse_args()
    if not 0 <= args.shard_index < args.shard_count:
        raise ValueError("Invalid shard index")
    samples=Path(args.samples)
    d=pd.read_csv(samples)
    required={"sample_id","entry_sec","role","family","direction"}
    if not required.issubset(d.columns):
        raise ValueError(f"Sample file missing columns: {sorted(required-set(d.columns))}")
    if d.sample_id.duplicated().any():
        raise ValueError("Duplicate sample IDs in matched manifest")
    roles=d.role.value_counts().to_dict()
    if roles.get("event") != 97 or roles.get("control") != 97:
        raise ValueError(f"Expected 97 event + 97 control rows; got {roles}")
    dates=sorted(pd.to_datetime(pd.to_numeric(d.entry_sec),unit="s",utc=True).dt.strftime("%Y-%m-%d").unique())
    if len(dates)!=30:
        raise ValueError(f"Expected 30 represented dates; got {len(dates)}")
    chosen=[day for i,day in enumerate(dates) if i % args.shard_count == args.shard_index]
    root=Path(args.output); root.mkdir(parents=True,exist_ok=True)
    results=[]
    for day in chosen:
        target=root/day
        cmd=[sys.executable,"scripts/prepare_exp0045c_event_windows.py",
             "--date",day,"--samples",str(samples),"--output",str(target),
             "--before","60","--after","60"]
        print("RUN",day,"shard",args.shard_index,flush=True)
        subprocess.run(cmd,check=True,env=os.environ.copy())
        meta=json.loads((target/"metadata.json").read_text())
        expected=int(((pd.to_datetime(pd.to_numeric(d.entry_sec),unit="s",utc=True).dt.strftime("%Y-%m-%d"))==day).sum())
        if meta["samples_in_date"] != expected:
            raise RuntimeError(f"{day}: extracted {meta['samples_in_date']} samples, expected {expected}")
        if meta["out_of_order_timestamps"] != 0:
            raise RuntimeError(f"{day}: out-of-order timestamps")
        results.append({
            "date":day,"samples":meta["samples_in_date"],"roles":meta["sample_roles"],
            "raw_messages":meta["raw_messages"],"raw_snapshots":meta["raw_snapshots"],
            "raw_updates":meta["raw_updates"],"window_messages":meta["window_messages"],
            "window_live_update_rows":meta["window_live_update_rows"],
            "baseline_price_level_rows":meta["baseline_price_level_rows"],
            "invalid_midpoint_window_messages":meta["invalid_midpoint_window_messages"],
            "out_of_order_timestamps":meta["out_of_order_timestamps"],
            "full_day_message_count":meta["raw_messages"]==86400,
            "usable_quote_windows":meta["invalid_midpoint_window_messages"]==0,
        })
        # Each daily archive is large; clear the HF cache after its output is safely written.
        shutil.rmtree("hf-cache",ignore_errors=True)
    manifest={
        "experiment":"EXP-0045C monthly matched event/control L2 windows",
        "sample_manifest":"EXP-0045C primary 30m matched sample from workflow 50124370194",
        "shard_index":args.shard_index,"shard_count":args.shard_count,
        "dates":chosen,"date_results":results,
        "total_samples":sum(x["samples"] for x in results),
        "total_window_states":sum(x["window_messages"] for x in results),
        "total_window_updates":sum(x["window_live_update_rows"] for x in results),
        "all_days_zero_out_of_order":all(x["out_of_order_timestamps"]==0 for x in results),
        "all_windows_valid_midpoint":all(x["usable_quote_windows"] for x in results),
        "all_days_full_message_count":all(x["full_day_message_count"] for x in results),
        "limitations":["L2 book deltas are not cancellation/participant labels.",
                       "No source-0 trade matching or forward outcomes in this stage.",
                       "Same-ms trade/book order remains ambiguous until the separate trade pass."]
    }
    (root/"shard_manifest.json").write_text(json.dumps(manifest,indent=2))
    print(json.dumps(manifest,indent=2),flush=True)


if __name__=="__main__":
    main()
