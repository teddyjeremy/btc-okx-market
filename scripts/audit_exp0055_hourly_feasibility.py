#!/usr/bin/env python3
"""EXP-0055 feasibility only: UTC-hour market-liquidity panel support.

This pass inspects timestamps and field coverage only. It does not calculate
forward returns, rank hours by profitability, or test trading hypotheses.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT=Path("input")
OUT=Path("research-output/exp0055-hourly-feasibility")
FIELDS=[
 "signed_flow","total_flow","spread_bps","bid_depth_10_avg",
 "ask_depth_10_avg","5m_realized_vol_12_bars_bps","5m_ret_6_bars_bps",
 "5m_atr_14_bps"
]

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 files=list(ROOT.rglob("btc_5m_panel_with_technical_indicators.parquet"))
 if len(files)!=1:
  raise RuntimeError(f"Expected exactly one EXP-0020 panel; found {len(files)}")
 x=pd.read_parquet(files[0]).sort_values("close_ms").reset_index(drop=True)
 required=["close_ms",*FIELDS]
 missing=[c for c in required if c not in x]
 if missing: raise RuntimeError(f"Missing required fields: {missing}")
 x["utc"]=pd.to_datetime(x.close_ms,unit="ms",utc=True)
 x["utc_hour"]=x.utc.dt.hour
 x["utc_date"]=x.utc.dt.strftime("%Y-%m-%d")
 x["delta_ms"]=x.close_ms.diff()
 x["contiguous_5m"]=x.delta_ms.eq(300000)
 # A panel row counts only when all base liquidity/flow fields are present.
 base=["signed_flow","total_flow","spread_bps","bid_depth_10_avg","ask_depth_10_avg"]
 x["base_complete"]=x[base].notna().all(axis=1)
 rows=[]
 for h in range(24):
  g=x[x.utc_hour.eq(h)]
  rows.append({
   "utc_hour":h,"rows":len(g),"active_dates":g.utc_date.nunique(),
   "complete_flow_book_rows":int(g.base_complete.sum()),
   "complete_flow_book_pct":float(g.base_complete.mean()*100) if len(g) else None,
   **{f"{c}_nonnull":int(g[c].notna().sum()) for c in FIELDS},
   "contiguous_5m_transitions":int(g.contiguous_5m.sum())
  })
 hourly=pd.DataFrame(rows)
 hourly.to_csv(OUT/"utc_hour_coverage.csv",index=False)
 daily=x.groupby("utc_date").agg(rows=("close_ms","size"),
  first_close=("utc", "min"),last_close=("utc","max"),
  complete_flow_book_rows=("base_complete","sum")).reset_index()
 daily.to_csv(OUT/"daily_coverage.csv",index=False)
 gaps=x.loc[x.delta_ms.notna() & x.delta_ms.ne(300000),["close_ms","delta_ms"]].copy()
 gaps["utc"]=pd.to_datetime(gaps.close_ms,unit="ms",utc=True)
 gaps.to_csv(OUT/"timestamp_gaps.csv",index=False)
 meta={
  "experiment":"EXP-0055 UTC-hour liquidity/flow feasibility audit",
  "purpose":"Timestamp and field-coverage audit only; no forward outcomes or hour rankings.",
  "panel_rows":len(x),"first_close_utc":x.utc.min().isoformat(),
  "last_close_utc":x.utc.max().isoformat(),"unique_dates":int(x.utc_date.nunique()),
  "timestamp_gap_rows":int(len(gaps)),"expected_interval_ms":300000,
  "required_fields":required,
  "field_nonnull":{c:int(x[c].notna().sum()) for c in FIELDS},
  "complete_flow_book_rows":int(x.base_complete.sum()),
  "utc_hours_with_data":int((hourly.rows>0).sum()),
  "minimum_hourly_rows":int(hourly.rows.min()),
  "minimum_hourly_active_dates":int(hourly.active_dates.min()),
  "decision_rule":"Proceed to a separately frozen descriptive/impact study only if all UTC hours have adequate repeated-day support and the core flow/book fields are sufficiently complete. Do not inspect forward returns in this pass.",
  "limitations":["UTC-hour buckets are not exchange-session identities.",
   "Displayed top-10 depth is not total liquidity or hidden liquidity.",
   "Aggregated flow does not identify institutions or individual traders.",
   "October 21-31 was previously inspected; November remains sealed.",
   "Final eight hours of October 31 lack trade coverage; missing intervals remain missing."]
 }
 (OUT/"metadata.json").write_text(json.dumps(meta,indent=2))
 print(json.dumps(meta,indent=2),flush=True)
 print(hourly.to_string(index=False),flush=True)

if __name__=="__main__": main()
