#!/usr/bin/env python3
"""EXP-0027A: one-second near-touch liquidity contraction and price-impact event study."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

BOOK=Path("input/q3_joined.parquet")
OUT=Path("research-output/exp0027a-liquidity-contraction")
OUT.mkdir(parents=True,exist_ok=True)
HORIZONS=(1,5,30,60,300)
ROLLING="1h"

def main():
    d=pd.read_parquet(BOOK,columns=[
      "sec","mid","spread_bps","signed_flow","total_flow",
      "bid_depth_1","ask_depth_1","bid_depth_5","ask_depth_5",
      "bid_depth_10","ask_depth_10","book_imbalance_10"
    ])
    d=d.dropna(subset=["sec","mid","spread_bps","bid_depth_10","ask_depth_10"])
    d=d.sort_values("sec").drop_duplicates("sec").reset_index(drop=True)
    d["sec"]=d.sec.astype("int64")
    prev_sec=d.sec.shift(1)
    exact_prev=(d.sec-prev_sec)==1
    for side in ["bid","ask"]:
        for lev in [1,5,10]:
            col=f"{side}_depth_{lev}"
            prev=d[col].shift(1)
            drop=((prev-d[col])/prev.replace(0,np.nan)*100).clip(lower=0)
            d[f"{side}_drop_pct_{lev}"]=drop.where(exact_prev)
    d["sell_flow"]=((d.total_flow-d.signed_flow)/2).clip(lower=0)
    d["buy_flow"]=((d.total_flow+d.signed_flow)/2).clip(lower=0)
    d["dt"]=pd.to_datetime(d.sec,unit="s",utc=True)
    ix=d.set_index("dt")
    # Only prior observations set thresholds; positive contractions define the tail.
    d["bid_drop_q99"]=ix.bid_drop_pct_10.where(ix.bid_drop_pct_10>0).rolling(
        ROLLING,closed="left",min_periods=100).quantile(.99).to_numpy()
    d["ask_drop_q99"]=ix.ask_drop_pct_10.where(ix.ask_drop_pct_10>0).rolling(
        ROLLING,closed="left",min_periods=100).quantile(.99).to_numpy()
    d["sell_flow_q75"]=ix.sell_flow.rolling(ROLLING,closed="left",min_periods=1800).quantile(.75).to_numpy()
    d["sell_flow_q90"]=ix.sell_flow.rolling(ROLLING,closed="left",min_periods=1800).quantile(.90).to_numpy()
    d["buy_flow_q75"]=ix.buy_flow.rolling(ROLLING,closed="left",min_periods=1800).quantile(.75).to_numpy()
    d["buy_flow_q90"]=ix.buy_flow.rolling(ROLLING,closed="left",min_periods=1800).quantile(.90).to_numpy()
    d["bid_unmatched"]=(
      d.bid_drop_pct_10.gt(d.bid_drop_q99)&d.sell_flow.le(d.sell_flow_q75)&exact_prev
    )
    d["bid_with_sell_flow"]=(
      d.bid_drop_pct_10.gt(d.bid_drop_q99)&d.sell_flow.ge(d.sell_flow_q90)&exact_prev
    )
    d["ask_unmatched"]=(
      d.ask_drop_pct_10.gt(d.ask_drop_q99)&d.buy_flow.le(d.buy_flow_q75)&exact_prev
    )
    d["ask_with_buy_flow"]=(
      d.ask_drop_pct_10.gt(d.ask_drop_q99)&d.buy_flow.ge(d.buy_flow_q90)&exact_prev
    )
    specs=[
      ("bid_depth_contraction_low_sell_flow","bid_unmatched","short","bid"),
      ("bid_depth_contraction_high_sell_flow","bid_with_sell_flow","short","bid"),
      ("ask_depth_contraction_low_buy_flow","ask_unmatched","long","ask"),
      ("ask_depth_contraction_high_buy_flow","ask_with_buy_flow","long","ask"),
    ]
    raw=[]
    for name,flag,direction,side in specs:
        idxs=np.flatnonzero(d[flag].to_numpy(dtype=bool))
        last=-10**18
        for i in idxs:
            t=int(d.sec.iloc[i])
            if t-last<60: continue
            row=d.iloc[i]
            prev=i-1
            raw.append({
              "event_type":name,"direction":direction,"trigger_sec":t,
              "trigger_ms":t*1000,"split":"development_oct01_20" if t*1000<pd.Timestamp("2026-10-21",tz="UTC").value//1_000_000 else "later_period_previously_inspected_oct21_31",
              "trigger_date":pd.Timestamp(row["dt"]).date().isoformat(),"mid":float(row.mid),
              "spread_bps":float(row.spread_bps),"sell_flow":float(row.sell_flow),
              "buy_flow":float(row.buy_flow),"signed_flow":float(row.signed_flow),
              "book_imbalance_10":float(row.book_imbalance_10),
              "depth_before":float(d[f"{side}_depth_10"].iloc[prev]),
              "depth_after":float(row[f"{side}_depth_10"]),
              "depth_drop_pct_10":float(row[f"{side}_drop_pct_10"]),
              "depth_drop_pct_1":float(row[f"{side}_drop_pct_1"]),
              "depth_drop_pct_5":float(row[f"{side}_drop_pct_5"]),
              "flow_threshold":float(row.sell_flow_q75 if side=="bid" and "low_sell" in name else
                                     row.sell_flow_q90 if side=="bid" else
                                     row.buy_flow_q75 if "low_buy" in name else row.buy_flow_q90),
            })
            last=t
    events=pd.DataFrame(raw)
    if events.empty:
        events=pd.DataFrame(columns=["event_type","direction","trigger_sec","trigger_ms","split","trigger_date"])
    # Map events to the one-second path; event trigger is observed at t, entry at t+1.
    sec=d.sec.to_numpy(np.int64); mid=d.mid.to_numpy(float); spread=d.spread_bps.to_numpy(float)
    depth_bid=d.bid_depth_10.to_numpy(float); depth_ask=d.ask_depth_10.to_numpy(float)
    idx_map={int(v):i for i,v in enumerate(sec)}
    outcomes=[]
    for r in events.itertuples(index=False):
        i=idx_map.get(int(r.trigger_sec))
        if i is None or i+1>=len(d) or sec[i+1]-sec[i]!=1: continue
        entry_i=i+1; entry_mid=mid[entry_i]; entry_spread=spread[entry_i]
        sign=1 if r.direction=="long" else -1
        for h in HORIZONS:
            end_i=entry_i+h
            if end_i>=len(d): continue
            path_sec=sec[entry_i:end_i+1]
            if len(path_sec)!=h+1 or not (np.diff(path_sec)==1).all(): continue
            path=mid[entry_i:end_i+1]
            exit_mid=float(mid[end_i]); exit_spread=float(spread[end_i])
            gross=sign*np.log(exit_mid/entry_mid)*10000
            spread_cost=(entry_spread+exit_spread)/2
            net=gross-spread_cost-2.0
            if sign>0:
                mfe=(np.nanmax(path)/entry_mid-1)*10000
                mae=(np.nanmin(path)/entry_mid-1)*10000
                depth_start=depth_ask[entry_i]
                depth_end=depth_ask[end_i]
            else:
                mfe=(entry_mid/np.nanmin(path)-1)*10000
                mae=(entry_mid/np.nanmax(path)-1)*10000
                depth_start=depth_bid[entry_i]
                depth_end=depth_bid[end_i]
            outcomes.append({
              "event_type":r.event_type,"direction":r.direction,"split":r.split,
              "trigger_sec":int(r.trigger_sec),"trigger_date":r.trigger_date,
              "horizon_sec":h,"gross_mid_return_bps":gross,
              "spread_cost_bps":spread_cost,"net_after_spread_plus2bps":net,
              "mfe_mid_bps":mfe,"mae_mid_bps":mae,
              "opposing_depth_recovery_pct":(depth_end/depth_start*100) if depth_start>0 else np.nan
            })
    out=pd.DataFrame(outcomes)
    events.to_csv(OUT/"liquidity_contraction_events.csv",index=False)
    out.to_csv(OUT/"event_outcomes.csv",index=False)
    if len(out):
        summary=out.groupby(["event_type","direction","split","horizon_sec"]).agg(
          events=("trigger_sec","nunique"),active_dates=("trigger_date","nunique"),
          mean_net_bps=("net_after_spread_plus2bps","mean"),
          median_net_bps=("net_after_spread_plus2bps","median"),
          win_rate_pct=("net_after_spread_plus2bps",lambda x:(x>0).mean()*100),
          p10_net_bps=("net_after_spread_plus2bps",lambda x:x.quantile(.1)),
          p90_net_bps=("net_after_spread_plus2bps",lambda x:x.quantile(.9)),
          median_mfe_bps=("mfe_mid_bps","median"),median_mae_bps=("mae_mid_bps","median"),
          median_opposing_depth_recovery_pct=("opposing_depth_recovery_pct","median")
        ).reset_index()
    else: summary=pd.DataFrame()
    summary.to_csv(OUT/"event_outcome_summary.csv",index=False)
    counts=events.groupby(["event_type","split"]).agg(events=("trigger_sec","nunique"),
      active_dates=("trigger_date","nunique"),median_depth_drop_pct=("depth_drop_pct_10","median"),
      median_sell_flow=("sell_flow","median"),median_buy_flow=("buy_flow","median")).reset_index() if len(events) else pd.DataFrame()
    counts.to_csv(OUT/"event_counts.csv",index=False)
    meta={
      "experiment":"EXP-0027A one-second near-touch depth contraction and price-impact event study",
      "primary_depth":"top-10 displayed bid/ask depth; top-1 and top-5 contraction recorded as context",
      "event_threshold":"Top-10 positive depth-drop percentage exceeds trailing 1h q99 of positive depth contractions; current second excluded",
      "flow_buckets":"Low-side-flow contraction uses trailing 1h q75 flow; high-side-flow contraction uses trailing 1h q90 flow; thresholds exclude current second",
      "interpretation":"Low trade flow with extreme depth contraction is an unmatched-contraction proxy, not proof of cancellations. High trade flow with depth contraction is a possible consumption event.",
      "directions":"Bid depth contraction tested for short response; ask depth contraction tested for long response",
      "outcomes":"1/5/30/60/300s forward midpoint returns, MFE/MAE and opposing-side depth recovery; spread crossing +2bps stress",
      "trade_flow":"One-second q3 joined signed/total flow combines source classes; do not attribute to normal or RPI separately. Source-specific minute aggregates are not used to label the one-second event.",
      "units":"Depth and flow quantities remain native exchange units; no BTC/USD conversion assumed",
      "deduplication":"Same event type triggers within 60 seconds merged; first trigger retained",
      "limitations":["Depth contraction can reflect executions, cancellations, price-level migration or feed effects; not exact cancellation identification.",
        "No queue position, hidden liquidity or participant identity.",
        "Forward horizons overlap and are discovery diagnostics, not complete trades.",
        "One venue, one month; October 21-31 previously inspected; new dates required."]
    }
    (OUT/"metadata.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps({"one_second_rows":len(d),"raw_event_rows":len(events),
      "event_counts":counts.to_dict(orient="records"),"outcome_rows":len(out)},indent=2),flush=True)

if __name__=="__main__":main()
