#!/usr/bin/env python3
"""Summarize pre-extracted EXP-0011 trades and reconstructed book changes."""
from __future__ import annotations
import argparse,json
from pathlib import Path
import numpy as np
import pandas as pd
from analyze_exp0011_absorption_footprints import build_summaries

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--events",required=True)
    ap.add_argument("--extraction",required=True)
    ap.add_argument("--output",default="research-output/exp0011-summary")
    args=ap.parse_args()
    events=pd.read_csv(args.events)
    events["entry_ms"]=events.entry_sec.astype("int64")*1000
    events["entry_utc"]=pd.to_datetime(events.entry_ms,unit="ms",utc=True)
    events=events.sort_values("entry_ms").reset_index(drop=True)
    events["event_id"]=np.arange(len(events))
    extraction=Path(args.extraction)
    trades=pd.read_csv(extraction/"event_taker_trades_by_price_second.csv")
    book=pd.read_csv(extraction/"event_book_level_changes.csv")
    mids=pd.read_csv(extraction/"event_book_mid_series.csv")
    present=set(trades.event_id.unique()) & set(book.event_id.unique())\n    events=events[events.event_id.isin(present)].copy()\n    out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    build_summaries(events,trades,book,mids,out)
    matched=pd.read_csv(out/"book_trade_price_second_match.csv")
    by_event=[]
    for e in events.itertuples():
        t=trades[trades.event_id==e.event_id]
        m=matched[matched.event_id==e.event_id]
        normal=float(t.loc[t.source==0,"trade_qty"].sum())
        rpi=float(t.loc[t.source==1,"trade_qty"].sum())
        matched_qty=float(m.trade_qty.sum())
        by_event.append({"event_id":int(e.event_id),"entry_utc":str(e.entry_utc),
          "split":e.split,"net_outcome_bps":float(e.net_after_spread_cost_and_funding_estimate),
          "normal_taker_qty":normal,"rpi_taker_qty":rpi,"matched_normal_taker_qty":matched_qty,
          "matched_trade_volume_coverage":matched_qty/normal if normal else np.nan})
    cov=pd.DataFrame(by_event)
    cov.to_csv(out/"matching_coverage_by_event.csv",index=False)
    meta={"events":len(events),"trade_aggregates":len(trades),"book_price_updates":len(book),
      "book_mid_observations":len(mids),"normal_taker_qty_in_windows":float(trades.loc[trades.source==0,"trade_qty"].sum()),
      "rpi_taker_qty_in_windows":float(trades.loc[trades.source==1,"trade_qty"].sum()),
      "matched_normal_taker_qty":float(matched.trade_qty.sum()),
      "overall_matched_trade_volume_coverage":float(matched.trade_qty.sum()/trades.loc[trades.source==0,"trade_qty"].sum()),
      "rpi_share_of_taker_qty":float(trades.loc[trades.source==1,"trade_qty"].sum()/trades.trade_qty.sum()),
      "caveat":"Matching coverage is the fraction of normal taker volume at a price/second where a corresponding visible-book price update exists. It is not the fraction of all execution volume fully reconciled to book changes."}
    (out/"matching_coverage_metadata.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps(meta,indent=2))
if __name__=="__main__": main()
