#!/usr/bin/env python3
"""EXP-0015: market-wide, chronological indicator screening of EXP-0014 panel.

Discovery only: no strategy promotion, no multiple-testing correction, and the
Oct 21-31 segment is explicitly already inspected. Targets include spread-crossing
approximation plus 2 bps stress, but exclude fees/funding/depth slippage.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd

IN = Path("input/btc_5m_full_market_time_panel.parquet")
OUT = Path("research-output/exp0015-marketwide-indicator-screen")
OUT.mkdir(parents=True, exist_ok=True)
HORIZONS = (1, 5, 15, 30, 60, 180)
MIN_N = 250

def eligible_features(df):
    excluded_exact = {"close_ms", "bucket_sec", "open_ms", "entry_mid",
                      "entry_spread_bps", "entry_long_ask_est", "entry_short_bid_est"}
    out=[]
    for c in df.columns:
        if c in excluded_exact or c.startswith(("long_", "short_", "forward_", "entry_")):
            continue
        if not pd.api.types.is_numeric_dtype(df[c]):
            continue
        # Exclude absolute OHLC price levels at all timeframes; retain returns,
        # normalized distances, ranges, basis, volatility and flow/book measures.
        if c in {"open","high","low","close","mid"} or c.endswith(("_open","_high","_low","_close","_mid")):
            continue
        if c.endswith("_ms") or c.endswith("_sec"):
            continue
        if df[c].nunique(dropna=True) <= 1:
            continue
        out.append(c)
    return out

def qstats(x, y):
    z=pd.DataFrame({"x":x,"y":y}).dropna()
    if len(z)<MIN_N or z.x.nunique()<4:
        return None
    try:
        q=pd.qcut(z.x.rank(method="first"),4,labels=False)+1
    except Exception:
        return None
    means=z.groupby(q,observed=True).y.mean()
    medians=z.groupby(q,observed=True).y.median()
    return {
      "q1_n":int((q==1).sum()),"q4_n":int((q==4).sum()),
      "q1_mean_bps":float(means.get(1,np.nan)),
      "q4_mean_bps":float(means.get(4,np.nan)),
      "q4_minus_q1_mean_bps":float(means.get(4,np.nan)-means.get(1,np.nan)),
      "q1_median_bps":float(medians.get(1,np.nan)),
      "q4_median_bps":float(medians.get(4,np.nan)),
    }

def main():
    df=pd.read_parquet(IN)
    if "close_ms" not in df: raise ValueError("close_ms missing")
    df["datetime_utc"]=pd.to_datetime(df.close_ms,unit="ms",utc=True)
    df["split"]=np.where(df.datetime_utc < pd.Timestamp("2026-10-21",tz="UTC"),
                         "development_oct01_20",
                         "later_period_previously_inspected_oct21_31")
    feats=eligible_features(df)
    rows=[]
    for h in HORIZONS:
      for side in ("long","short"):
        target=f"{side}_exec_plus_2bps_stress_{h}m_bps"
        if target not in df: raise ValueError(f"Missing target {target}")
        for split,g in df.groupby("split",sort=False):
          y=g[target]
          valid=y.notna()
          for f in feats:
            x=g[f]
            mask=valid & x.notna() & np.isfinite(x) & np.isfinite(y)
            n=int(mask.sum())
            if n<MIN_N: continue
            xx=x[mask]; yy=y[mask]
            rho=xx.corr(yy,method="spearman")
            qs=qstats(xx,yy)
            if qs is None: continue
            rows.append({"horizon_min":h,"side":side,"split":split,
                         "feature":f,"n":n,"spearman_rho":float(rho),
                         "mean_net_bps":float(yy.mean()),
                         "median_net_bps":float(yy.median()),
                         "win_rate_pct":float((yy>0).mean()*100),
                         **qs})
    res=pd.DataFrame(rows)
    res.to_csv(OUT/"feature_screen_all.csv",index=False)
    tops=[]
    for (h,side,split),g in res.groupby(["horizon_min","side","split"]):
      for metric in ("spearman_rho","q4_minus_q1_mean_bps"):
        z=g.assign(abs_metric=g[metric].abs()).sort_values("abs_metric",ascending=False).head(40)
        for _,r in z.iterrows():
          tops.append({"horizon_min":h,"side":side,"split":split,
                       "ranking_metric":metric,"feature":r.feature,"n":r.n,
                       "spearman_rho":r.spearman_rho,
                       "q1_mean_bps":r.q1_mean_bps,
                       "q4_mean_bps":r.q4_mean_bps,
                       "q4_minus_q1_mean_bps":r.q4_minus_q1_mean_bps,
                       "mean_net_bps":r.mean_net_bps,"win_rate_pct":r.win_rate_pct})
    pd.DataFrame(tops).to_csv(OUT/"top_feature_leads.csv",index=False)
    coverage=[]
    for h in HORIZONS:
      for side in ("long","short"):
        c=f"{side}_exec_plus_2bps_stress_{h}m_bps"
        for split,g in df.groupby("split"):
          y=g[c].dropna()
          coverage.append({"horizon_min":h,"side":side,"split":split,
                           "n_valid":len(y),"mean_net_bps":float(y.mean()) if len(y) else None,
                           "median_net_bps":float(y.median()) if len(y) else None,
                           "win_rate_pct":float((y>0).mean()*100) if len(y) else None})
    pd.DataFrame(coverage).to_csv(OUT/"baseline_outcome_coverage.csv",index=False)
    meta={
      "experiment":"EXP-0015 market-wide indicator screen",
      "input_rows":len(df),"feature_count_screened":len(feats),
      "screen_rows":len(res),"horizons_min":list(HORIZONS),
      "split_definition":"development Oct1-20; Oct21-31 previously inspected, not untouched OOS",
      "minimum_pairwise_observations":MIN_N,
      "feature_exclusions":"absolute OHLC price levels, timestamps, entry and forward outcome fields",
      "target_definition":"spread-crossing estimate plus additional 2bps stress; fees, funding cashflows and depth-aware slippage excluded",
      "status":"discovery screen only; no multiple-testing correction; overlapping forward outcomes; not a trading rule",
      "feature_names":feats
    }
    (OUT/"metadata.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps({k:v for k,v in meta.items() if k!="feature_names"},indent=2))
    print("BASELINES")
    print(pd.DataFrame(coverage).to_string(index=False))
    print("TOP LEADS EXAMPLE")
    print(pd.DataFrame(tops).query("ranking_metric == 'spearman_rho'").sort_values("spearman_rho",key=lambda s:s.abs(),ascending=False).head(30).to_string(index=False))

if __name__=="__main__": main()
