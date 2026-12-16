#!/usr/bin/env python3
"""EXP-0037 hourly positioning/price quadrants and cohort response map."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

PANEL=Path("input/btc_5m_full_market_time_panel.parquet")
OUT=Path("research-output/exp0037-hourly-positioning-quadrants")
SPLIT_MS=int(pd.Timestamp("2026-10-21",tz="UTC").timestamp()*1000)
HORIZONS=(15,30,60,180)

def daily_boot(values,seed,n=5000):
    d=pd.Series(values).dropna().to_numpy(float)
    if len(d)<8:return [None,None],None
    rng=np.random.default_rng(seed); b=np.empty(n)
    for i in range(n):b[i]=rng.choice(d,len(d),replace=True).mean()
    lo,hi=np.quantile(b,[.025,.975])
    obs=d.mean(); z=d-obs
    null=np.empty(n)
    for i in range(n):null[i]=rng.choice(z,len(z),replace=True).mean()
    p=(np.abs(null)>=abs(obs)).sum()
    return [float(lo),float(hi)],float((p+1)/(n+1))

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    x=pd.read_parquet(PANEL).sort_values("close_ms").reset_index(drop=True)
    required=["close_ms","close","5m_ret_12_bars_bps","oi_1h_oi_contracts_pct_change_1",
      "ls_accounts_1h_long_short_account_ratio","top_accounts_1h_top_trader_long_short_account_ratio",
      "top_positions_1h_top_trader_long_short_position_ratio"]
    missing=[c for c in required if c not in x]
    if missing:raise RuntimeError(f"Missing required columns: {missing}")
    if x.close_ms.duplicated().any():raise RuntimeError("Duplicate panel timestamps")
    x["utc"]=pd.to_datetime(x.close_ms,unit="ms",utc=True)
    x["utc_date"]=x.utc.dt.strftime("%Y-%m-%d")
    x["split"]=np.where(x.close_ms<SPLIT_MS,"oct01_20_development","oct21_31_previously_inspected")
    x["hour"]=x.utc.dt.floor("h")
    # Exactly one observation per UTC hour: first completed 5m row.
    h=x.groupby("hour",sort=True).head(1).copy().reset_index(drop=True)
    h["price_1h_bps"]=pd.to_numeric(h["5m_ret_12_bars_bps"],errors="coerce")
    h["oi_change_pct"]=pd.to_numeric(h["oi_1h_oi_contracts_pct_change_1"],errors="coerce")
    h["all_account_ratio"]=pd.to_numeric(h["ls_accounts_1h_long_short_account_ratio"],errors="coerce")
    h["top_account_ratio"]=pd.to_numeric(h["top_accounts_1h_top_trader_long_short_account_ratio"],errors="coerce")
    h["top_position_ratio"]=pd.to_numeric(h["top_positions_1h_top_trader_long_short_position_ratio"],errors="coerce")
    # Ratios >1 indicate more long-oriented counts/positions than shorts, not net exposure.
    h["account_divergence"]=np.log(h.top_account_ratio.clip(lower=1e-9))-np.log(h.all_account_ratio.clip(lower=1e-9))
    h["position_vs_account_divergence"]=np.log(h.top_position_ratio.clip(lower=1e-9))-np.log(h.top_account_ratio.clip(lower=1e-9))
    h["price_state"]=np.where(h.price_1h_bps>0,"price_up",np.where(h.price_1h_bps<0,"price_down","price_flat"))
    h["oi_state"]=np.where(h.oi_change_pct>0,"oi_up",np.where(h.oi_change_pct<0,"oi_down","oi_flat"))
    h["quadrant"]=h.price_state+"_"+h.oi_state
    # Directional positioning divergence uses contemporaneous observed aggregate ratios only.
    h["account_divergence_state"]=np.where(h.account_divergence>0,"top_accounts_more_long_tilted",
       np.where(h.account_divergence<0,"top_accounts_less_long_tilted","no_divergence"))
    h["position_divergence_state"]=np.where(h.position_vs_account_divergence>0,"top_positions_more_long_tilted",
       np.where(h.position_vs_account_divergence<0,"top_positions_less_long_tilted","no_divergence"))
    # Outcomes use the panel's forward executable-side +2bps stress columns; no trade management implied.
    rows=[]
    for _,r in h.iterrows():
      for direction in ("long","short"):
       for horizon in HORIZONS:
        col=f"{direction}_exec_plus_2bps_stress_{horizon}m_bps"
        if col not in h:raise RuntimeError(f"Missing outcome column {col}")
        val=pd.to_numeric(pd.Series([r[col]]),errors="coerce").iloc[0]
        if pd.notna(val):
         rows.append({"close_ms":int(r.close_ms),"utc_date":r.utc_date,"split":r.split,
          "direction":direction,"horizon_min":horizon,"quadrant":r.quadrant,
          "account_divergence_state":r.account_divergence_state,
          "position_divergence_state":r.position_divergence_state,
          "price_1h_bps":r.price_1h_bps,"oi_change_pct":r.oi_change_pct,
          "account_divergence":r.account_divergence,
          "position_vs_account_divergence":r.position_vs_account_divergence,
          "directional_outcome_bps":float(val)})
    outcomes=pd.DataFrame(rows)
    outcomes.to_csv(OUT/"hourly_positioning_outcomes.csv",index=False)
    summary=[]
    group_cols=["split","quadrant","account_divergence_state","position_divergence_state","direction","horizon_min"]
    for key,g in outcomes.groupby(group_cols,dropna=False):
      daily=g.groupby("utc_date").directional_outcome_bps.mean()
      ci,p=daily_boot(daily,seed=37000+len(summary))
      v=g.directional_outcome_bps
      summary.append({**dict(zip(group_cols,key)),"n_hourly_observations":int(len(g)),
       "active_dates":int(g.utc_date.nunique()),"mean_bps":float(v.mean()),"median_bps":float(v.median()),
       "win_rate_pct":float((v>0).mean()*100),"p10_bps":float(v.quantile(.1)),
       "daily_cluster_ci95":ci,"daily_bootstrap_p":p})
    pd.DataFrame(summary).to_csv(OUT/"positioning_quadrant_summary.csv",index=False)
    # Data coverage and repeated-hour audit
    coverage={}
    for c in ["oi_change_pct","all_account_ratio","top_account_ratio","top_position_ratio"]:
      coverage[c]={"observations":int(h[c].notna().sum()),"first":str(h.loc[h[c].notna(),"utc"].min()),
       "last":str(h.loc[h[c].notna(),"utc"].max()),"missing_pct":float(h[c].isna().mean()*100)}
    meta={"panel_rows":int(len(x)),"hourly_sample_rows":int(len(h)),
      "hourly_duplicates":int(h.hour.duplicated().sum()),"first_hour":str(h.hour.min()),
      "last_hour":str(h.hour.max()),"split_counts":h.groupby("split").size().to_dict(),
      "feature_coverage":coverage,"interpretation":"Descriptive cohort map, not causal attribution or strategy test.",
      "limitations":["One sample per UTC hour; no intrahour positioning inference.",
       "Hourly OI and ratios are aggregate public measures, not participant identities or net positions.",
       "Ratios are not directly comparable as exact quantities across populations.",
       "Forward outcomes overlap across adjacent hourly observations and are not independent trades.",
       "October 21-31 was previously inspected, not a pristine holdout.",
       "The panel outcome columns use the documented +2bps stress convention; no account-specific fees/funding or dynamic trade exits."]}
    (OUT/"metadata.json").write_text(json.dumps(meta,indent=2,default=str))
    print(json.dumps({"panel_rows":len(x),"hourly_rows":len(h),"outcome_rows":len(outcomes),
      "summary_rows":len(summary),"coverage":coverage},indent=2,default=str),flush=True)
if __name__=="__main__":main()
