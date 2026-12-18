#!/usr/bin/env python3
"""Extract 5000-level L2 windows for all 1,111 EXP-0043 rejection events.

Full-catalogue extension; uses the frozen EXP-0043 sample universe unchanged.
"""
from __future__ import annotations
import argparse,json,os,shutil,subprocess,sys
from pathlib import Path
import pandas as pd

EXPECTED={"12bar_high_rejection":539,"12bar_low_rejection":572}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--samples",required=True)
    ap.add_argument("--output",required=True)
    ap.add_argument("--shard-index",type=int,required=True)
    ap.add_argument("--shard-count",type=int,default=3)
    a=ap.parse_args()
    if not 0<=a.shard_index<a.shard_count: raise ValueError("Invalid shard index")
    d=pd.read_csv(a.samples)
    if len(d)!=1111 or d.sample_id.duplicated().any(): raise ValueError("Expected 1,111 unique rejection samples")
    if d.role.ne("event").any() or d.family.value_counts().to_dict()!=EXPECTED:
        raise ValueError("Unexpected event roles/family counts")
    dates=sorted(pd.to_datetime(pd.to_numeric(d.entry_sec),unit="s",utc=True).dt.strftime("%Y-%m-%d").unique())
    if len(dates)!=31: raise ValueError(f"Expected 31 dates, got {len(dates)}")
    chosen=[day for i,day in enumerate(dates) if i%a.shard_count==a.shard_index]
    root=Path(a.output); root.mkdir(parents=True,exist_ok=True); results=[]
    for day in chosen:
        target=root/day
        cmd=[sys.executable,"scripts/prepare_exp0045c_event_windows.py","--date",day,
             "--samples",a.samples,"--output",str(target),"--before","60","--after","60"]
        print("RUN",day,"shard",a.shard_index,flush=True)
        subprocess.run(cmd,check=True,env=os.environ.copy())
        meta=json.loads((target/"metadata.json").read_text())
        day_mask=pd.to_datetime(pd.to_numeric(d.entry_sec),unit="s",utc=True).dt.strftime("%Y-%m-%d").eq(day)
        expected_day=int(day_mask.sum())
        day_families=d.loc[day_mask,"family"].value_counts().to_dict()
        if meta["samples_in_date"]!=expected_day: raise RuntimeError(f"{day}: sample count mismatch")
        if meta["out_of_order_timestamps"]!=0: raise RuntimeError(f"{day}: out-of-order timestamps")
        if meta["invalid_midpoint_window_messages"]!=0: raise RuntimeError(f"{day}: invalid midpoint messages")
        if meta["raw_messages"]!=86400 or meta["raw_snapshots"]!=96 or meta["raw_updates"]!=86304:
            raise RuntimeError(f"{day}: unexpected daily source message counts")
        results.append({"date":day,"samples":meta["samples_in_date"],"families":day_families,
            "raw_messages":meta["raw_messages"],"raw_snapshots":meta["raw_snapshots"],
            "raw_updates":meta["raw_updates"],"window_messages":meta["window_messages"],
            "window_live_update_rows":meta["window_live_update_rows"],
            "baseline_price_level_rows":meta["baseline_price_level_rows"],
            "invalid_midpoint_window_messages":meta["invalid_midpoint_window_messages"],
            "out_of_order_timestamps":meta["out_of_order_timestamps"]})
        shutil.rmtree("hf-cache",ignore_errors=True)
    manifest={"experiment":"EXP-0045C full rejection-catalogue event windows",
        "source_catalogue_workflow":50090643372,"total_events":sum(x["samples"] for x in results),
        "shard_index":a.shard_index,"shard_count":a.shard_count,"dates":chosen,"date_results":results,
        "all_days_full_message_count":all(x["raw_messages"]==86400 for x in results),
        "all_days_zero_out_of_order":all(x["out_of_order_timestamps"]==0 for x in results),
        "all_windows_valid_midpoint":all(x["invalid_midpoint_window_messages"]==0 for x in results),
        "limitations":["Book changes are not cancellation labels or participant identities.",
          "No source-0 trade matching or forward outcome analysis in this extraction stage.",
          "Each event has a 60s pre/post window; no claim of executable fills."]}
    (root/"shard_manifest.json").write_text(json.dumps(manifest,indent=2))
    print(json.dumps(manifest,indent=2),flush=True)
if __name__=="__main__": main()
