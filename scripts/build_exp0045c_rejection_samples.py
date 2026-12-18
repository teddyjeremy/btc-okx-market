#!/usr/bin/env python3
"""Build the frozen full October EXP-0043 rejection-event sample manifest."""
import argparse
from pathlib import Path
import pandas as pd

EXPECTED={"12bar_high_rejection":539,"12bar_low_rejection":572}

def build_samples(catalogue: pd.DataFrame) -> pd.DataFrame:
    required={"entry_sec","family","direction"}
    missing=required-set(catalogue.columns)
    if missing: raise ValueError(f"Catalogue missing columns: {sorted(missing)}")
    d=catalogue[catalogue.family.isin(EXPECTED)].copy()
    d["entry_sec"]=pd.to_numeric(d.entry_sec,errors="raise").astype("int64")
    counts=d.family.value_counts().to_dict()
    if counts!=EXPECTED: raise ValueError(f"Expected rejection family counts {EXPECTED}, got {counts}")
    d["sample_id"]="event-"+d.entry_sec.astype(str)+"-"+d.family
    d["role"]="event"
    if d.sample_id.duplicated().any(): raise ValueError("Duplicate event sample IDs")
    if d.entry_sec.duplicated().any(): raise ValueError("Duplicate signal-close timestamps across rejection families")
    dates=pd.to_datetime(d.entry_sec,unit="s",utc=True).dt.strftime("%Y-%m-%d")
    if dates.nunique()!=31: raise ValueError(f"Expected all 31 October dates, got {dates.nunique()}")
    if dates.min()!="2026-10-01" or dates.max()!="2026-10-31": raise ValueError("Unexpected date range")
    sorted_entry_sec=d.entry_sec.sort_values().reset_index(drop=True)
    if sorted_entry_sec.diff().dropna().min()<300:
        raise ValueError("Rejection windows overlap at the 120s extraction width")
    return d[["sample_id","entry_sec","role","family","direction"]].sort_values(
        ["entry_sec","family"]).reset_index(drop=True)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--catalogue",required=True)
    ap.add_argument("--output",required=True)
    a=ap.parse_args()
    samples=build_samples(pd.read_csv(a.catalogue))
    Path(a.output).parent.mkdir(parents=True,exist_ok=True)
    samples.to_csv(a.output,index=False)
    print({"events":len(samples),"families":samples.family.value_counts().to_dict(),
        "dates":pd.to_datetime(samples.entry_sec,unit="s",utc=True).dt.strftime("%Y-%m-%d").nunique(),
        "first_entry_sec":int(samples.entry_sec.min()),"last_entry_sec":int(samples.entry_sec.max()),
        "min_gap_sec":int(samples.entry_sec.sort_values().diff().dropna().min())})
if __name__=="__main__": main()
