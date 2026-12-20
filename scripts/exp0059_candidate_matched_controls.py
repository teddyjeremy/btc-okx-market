from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
from analyze_5m_strategy_discovery import (
    build_bars, add_features, add_multi_timeframe_features, DEV_END
)
from replay_5m_regime_candidates import add_regimes, load_seconds

SOURCE=Path("q3-source/q3_joined.parquet")
OUT=Path("research-output/exp0059-matched-controls")
OUT.mkdir(parents=True,exist_ok=True)
HORIZONS=(15,30,60)
MAX_FORWARD=180*60
SEED=59

def main():
    if not SOURCE.exists(): raise FileNotFoundError(SOURCE)
    print("BUILDING_CAUSAL_5M_PANEL",flush=True)
    x=add_multi_timeframe_features(add_features(build_bars(SOURCE)),SOURCE)
    x,thresholds=add_regimes(x)
    x=x[x.eligible_bar & (x.regime_trend=="trend_down") &
        (x.regime_vol=="middle_volatility")].copy()
    q20=thresholds["momentum_6bars_q20"]
    # Frozen candidate events and near-threshold controls; no thresholds re-estimated.
    x["group"]=np.select([
        x.momentum_6bars_bps<=q20,
        (x.momentum_6bars_bps>q20)&(x.momentum_6bars_bps<=float(
            x.loc[(x.bar_start>=int(pd.Timestamp("2026-10-01",tz="UTC").timestamp())) &
                  (x.bar_start<DEV_END) & x.eligible_bar,"momentum_6bars_bps"].quantile(.40)))
    ],["candidate_A","near_threshold_control"],default="exclude")
    x=x[x.group!="exclude"].copy()
    x["date"]=pd.to_datetime(x.bar_start,unit="s",utc=True).dt.strftime("%Y-%m-%d")
    x["hour"]=pd.to_datetime(x.bar_start,unit="s",utc=True).dt.hour
    # Strictly prior/decision-time covariates only. Momentum itself is deliberately
    # not matched: the q20 boundary is the treatment contrast being tested.
    features=["htf_1h_trend_3period_bps","htf_1h_volatility_8periods",
              "mean_spread_bps","realized_vol_12bars","flow_imbalance_6bars",
              "depth_imbalance","depth_imbalance_change"]
    x=x.replace([np.inf,-np.inf],np.nan)
    x=x.dropna(subset=features+["entry_mid","bar_start","momentum_6bars_bps"])
    dev=x[(x.bar_start>=int(pd.Timestamp("2026-10-01",tz="UTC").timestamp()))&(x.bar_start<DEV_END)]
    med=dev[features].median()
    scale=dev[features].std().replace(0,1).fillna(1)
    z=(x[features]-med)/scale
    for i,c in enumerate(features): x["z_"+c]=z[c]
    zcols=["z_"+c for c in features]
    # Only candidate/control rows with full 180m forward window in source will be
    # considered after quote-path QA; matching is same UTC date and hour.
    secs,mids,spreads=load_seconds(SOURCE)
    if len(secs)==0 or np.any(np.diff(secs)<=0) or np.any(~np.isfinite(mids)) or np.any(mids<=0):
        raise RuntimeError("Malformed second-level quote path")
    def has_window(sec):
        i=np.searchsorted(secs,sec)
        j=np.searchsorted(secs,sec+MAX_FORWARD,side="right")
        return i<len(secs) and secs[i]==sec and j>i+1 and secs[j-1]>=sec+MAX_FORWARD-1 and np.max(np.diff(secs[i:j]))<=2
    x["entry_sec"]=x.bar_start.astype("int64")+300
    x=x[x.entry_sec.map(has_window)].copy()
    candidates=x[x.group=="candidate_A"].sort_values("entry_sec")
    controls=x[x.group=="near_threshold_control"].sort_values("entry_sec")
    used=set(); matched=[]; last_event_end=-1
    # Greedy chronological, one-to-one matching without replacement; controls also
    # cannot overlap any already-selected candidate/control 180m outcome window.
    for e in candidates.itertuples(index=False):
        if int(e.entry_sec)<=last_event_end: continue
        pool=controls[(controls.date==e.date)&(controls.hour==e.hour)&
                      (~controls.entry_sec.isin(used))&
                      (controls.entry_sec>int(e.entry_sec)-MAX_FORWARD)&
                      (controls.entry_sec<int(e.entry_sec)+MAX_FORWARD)]
        if pool.empty: continue
        dist=((pool[zcols].to_numpy()-np.array([getattr(e,c) for c in zcols]))**2).mean(axis=1)**0.5
        k=int(np.argmin(dist)); c=pool.iloc[k]
        if float(dist[k])>2.5: continue
        if int(c.entry_sec)<=last_event_end: continue
        matched.append((e,c,float(dist[k])))
        used.add(int(c.entry_sec)); last_event_end=int(e.entry_sec)+MAX_FORWARD
    rows=[]
    for pair_id,(e,c,distance) in enumerate(matched,1):
        for role,row in [("candidate_A",e),("control",c)]:
            i=int(np.searchsorted(secs,int(row.entry_sec)))
            entry=mids[i]
            for h in HORIZONS:
                end=int(row.entry_sec)+h*60
                j=np.searchsorted(secs,end,side="right")
                path=(mids[i:j]/entry-1)*10000
                rows.append({"pair_id":pair_id,"role":role,"date":row.date,"hour":int(row.hour),
                    "bar_start":int(row.bar_start),"entry_sec":int(row.entry_sec),
                    "match_distance":distance,"momentum_6bars_bps":float(row.momentum_6bars_bps),
                    "horizon_minutes":h,"mfe_bps":float(path.max()),"mae_bps":float(path.min()),
                    "close_bps":float(path[-1])})
    outcomes=pd.DataFrame(rows)
    if outcomes.empty: raise RuntimeError("No matched pairs survived strict support/coverage rules")
    outcomes.to_csv(OUT/"matched_outcomes.csv",index=False)
    pair=outcomes.pivot(index=["pair_id","date","hour","horizon_minutes"],columns="role",
                        values=["mfe_bps","mae_bps","close_bps"]).reset_index()
    summaries=[]
    rng=np.random.default_rng(SEED)
    for h,g in pair.groupby("horizon_minutes"):
        for metric in ["mfe_bps","mae_bps","close_bps"]:
            diff=g[(metric,"candidate_A")]-g[(metric,"control")]
            # Cluster bootstrap by UTC date, retaining all pairs on sampled days.
            dates=g.date.unique(); boot=[]
            for _ in range(5000):
                sampled=rng.choice(dates,size=len(dates),replace=True)
                vals=[]
                for d in sampled:
                    vals.extend(diff[g.date.to_numpy()==d].tolist())
                if vals: boot.append(float(np.mean(vals)))
            summaries.append({"horizon_minutes":int(h),"metric":metric,"pairs":int(len(g)),
                "dates":int(g.date.nunique()),"candidate_mean":float(g[(metric,"candidate_A")].mean()),
                "control_mean":float(g[(metric,"control")].mean()),"paired_difference":float(diff.mean()),
                "bootstrap_95ci_low":float(np.quantile(boot,.025)),
                "bootstrap_95ci_high":float(np.quantile(boot,.975))})
    pd.DataFrame(summaries).to_csv(OUT/"matched_control_summary.csv",index=False)
    metadata={"experiment":"EXP-0059","source_run_id":49125652559,
      "frozen_candidate_q20_bps":q20,"development_q40_bps":float(
        dev.momentum_6bars_bps.quantile(.40)),"thresholds":thresholds,
      "eligible_candidate_rows":int((x.group=="candidate_A").sum()),
      "eligible_near_threshold_rows":int((x.group=="near_threshold_control").sum()),
      "matched_pairs":len(matched),"matched_dates":int(outcomes.date.nunique()),
      "features_matched":features,"matching":"same UTC date and hour; nearest standardized Euclidean distance; no replacement; distance <=2.5; momentum deliberately not matched because q20 cutoff is treatment contrast; globally non-overlapping 180m windows",
      "outcomes":"observed one-second midpoint MFE/MAE/close at 15/30/60m; descriptive path outcomes, not executable fills/P&L",
      "limitations":["October 21-31 was previously inspected and is not pristine OOS.",
      "Greedy matching is not randomized; residual confounding remains.",
      "No direct liquidation feed or participant identity.",
      "Midpoint excursion outcomes omit spread, fees, funding, queue, latency, market impact.",
      "No claim of causality; bootstrap clusters by UTC date.",
      "Candidate/control event count may be reduced by strict same-hour support and 180m non-overlap."]}
    (OUT/"metadata.json").write_text(json.dumps(metadata,indent=2))
    print("EXP0059_COMPLETE",json.dumps(metadata,indent=2),flush=True)
    print(pd.DataFrame(summaries).to_string(index=False),flush=True)
if __name__=="__main__": main()
