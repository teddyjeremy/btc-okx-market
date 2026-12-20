from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
from analyze_5m_strategy_discovery import (
    build_bars, add_features, add_multi_timeframe_features, DEV_START, DEV_END
)
from replay_5m_regime_candidates import add_regimes, load_seconds

SOURCE=Path("q3-source/q3_joined.parquet")
OUT=Path("research-output/exp0059b-matched-controls")
OUT.mkdir(parents=True,exist_ok=True)
HORIZONS=(15,30,60)
WINDOW=60*60
SEED=5959

def overlaps(a,b,intervals):
    return any(a < end and b > start for start,end in intervals)

def main():
    if not SOURCE.exists(): raise FileNotFoundError(SOURCE)
    print("BUILDING_CAUSAL_5M_PANEL",flush=True)
    base=add_multi_timeframe_features(add_features(build_bars(SOURCE)),SOURCE)
    # Freeze both quantiles on all eligible development bars, exactly as candidate A's
    # q20 was frozen; do not estimate q40 on the filtered regime subset.
    dev_all=base[(base.bar_start>=DEV_START)&(base.bar_start<DEV_END)&base.eligible_bar]
    q20=float(dev_all.momentum_6bars_bps.quantile(.20))
    q40=float(dev_all.momentum_6bars_bps.quantile(.40))
    if not np.isfinite(q20) or not np.isfinite(q40) or q40<=q20:
        raise RuntimeError(f"Invalid frozen momentum thresholds q20={q20}, q40={q40}")
    x,thresholds=add_regimes(base)
    x=x[x.eligible_bar&(x.regime_trend=="trend_down")&
        (x.regime_vol=="middle_volatility")].copy()
    x["group"]=np.select([
        x.momentum_6bars_bps<=q20,
        (x.momentum_6bars_bps>q20)&(x.momentum_6bars_bps<=q40)
    ],["candidate_A","near_threshold_control"],default="exclude")
    x=x[x.group!="exclude"].copy()
    x["date"]=pd.to_datetime(x.bar_start,unit="s",utc=True).dt.strftime("%Y-%m-%d")
    x["hour"]=pd.to_datetime(x.bar_start,unit="s",utc=True).dt.hour
    x["six_hour_block"]=x.hour//6
    features=["htf_1h_trend_3period_bps","htf_1h_volatility_8periods",
              "mean_spread_bps","realized_vol_12bars","flow_imbalance_6bars",
              "depth_imbalance","depth_imbalance_change"]
    x=x.replace([np.inf,-np.inf],np.nan).dropna(subset=features+["bar_start","momentum_6bars_bps"])
    dev=x[(x.bar_start>=DEV_START)&(x.bar_start<DEV_END)]
    med=dev[features].median(); scale=dev[features].std().replace(0,1).fillna(1)
    z=(x[features]-med)/scale
    for c in features: x["z_"+c]=z[c]
    zcols=["z_"+c for c in features]
    secs,mids,spreads=load_seconds(SOURCE)
    if len(secs)==0 or np.any(np.diff(secs)<=0) or np.any(~np.isfinite(mids)) or np.any(mids<=0):
        raise RuntimeError("Malformed second-level quote path")
    def has_window(sec):
        i=np.searchsorted(secs,sec); j=np.searchsorted(secs,sec+WINDOW,side="right")
        return i<len(secs) and secs[i]==sec and j>i+1 and secs[j-1]>=sec+WINDOW-1 and np.max(np.diff(secs[i:j]))<=2
    x["entry_sec"]=x.bar_start.astype("int64")+300
    x=x[x.entry_sec.map(has_window)].copy()
    candidates=x[x.group=="candidate_A"].sort_values("entry_sec")
    controls=x[x.group=="near_threshold_control"].sort_values("entry_sec")
    selected_intervals=[]; used_controls=set(); matched=[]
    # Each selected candidate and control gets its own 60m interval. All intervals
    # are checked against every previously selected interval; candidate/control pair
    # intervals must also be mutually disjoint.
    for e in candidates.itertuples(index=False):
        es=int(e.entry_sec); ee=es+WINDOW
        if overlaps(es,ee,selected_intervals): continue
        pool=controls[(controls.date==e.date)&(controls.six_hour_block==e.six_hour_block)&
                      (~controls.entry_sec.isin(used_controls))]
        pool=pool[(pool.entry_sec-es>=WINDOW)|(es-pool.entry_sec>=WINDOW)]
        if pool.empty: continue
        valid=[]
        for idx,c in pool.iterrows():
            cs=int(c.entry_sec); ce=cs+WINDOW
            if overlaps(cs,ce,selected_intervals) or (cs<ee and ce>es): continue
            dist=float(np.sqrt(np.mean((c[zcols].to_numpy(dtype=float)-
                np.array([getattr(e,k) for k in zcols],dtype=float))**2)))
            if dist<=2.5: valid.append((dist,idx))
        if not valid: continue
        dist,idx=min(valid,key=lambda t:t[0]); c=controls.loc[idx]
        cs=int(c.entry_sec); ce=cs+WINDOW
        matched.append((e,c,dist))
        selected_intervals.extend([(es,ee),(cs,ce)])
        used_controls.add(cs)
    if not matched: raise RuntimeError("No matched pairs survived strict disjoint-window support")
    rows=[]
    for pair_id,(e,c,distance) in enumerate(matched,1):
        for role,row in [("candidate_A",e),("control",c)]:
            i=int(np.searchsorted(secs,int(row.entry_sec))); entry=float(mids[i])
            for h in HORIZONS:
                end=int(row.entry_sec)+h*60; j=np.searchsorted(secs,end,side="right")
                path=(mids[i:j]/entry-1)*10000
                if len(path)==0: raise RuntimeError("Empty outcome path")
                rows.append({"pair_id":pair_id,"role":role,"date":row.date,"hour":int(row.hour),
                    "six_hour_block":int(row.six_hour_block),"bar_start":int(row.bar_start),
                    "entry_sec":int(row.entry_sec),"match_distance":distance,
                    "momentum_6bars_bps":float(row.momentum_6bars_bps),
                    "horizon_minutes":h,"mfe_bps":float(path.max()),
                    "mae_bps":float(path.min()),"close_bps":float(path[-1])})
    outcomes=pd.DataFrame(rows)
    outcomes.to_csv(OUT/"matched_outcomes.csv",index=False)
    # Hour differs between matched candidate/control rows; it is descriptive metadata only,
    # never a pivot key. Keeping it in the key silently split each pair and erased diffs.
    pair=outcomes.pivot(index=["pair_id","date","horizon_minutes"],columns="role",
                        values=["mfe_bps","mae_bps","close_bps"]).reset_index()
    summaries=[]; rng=np.random.default_rng(SEED)
    for h,g in pair.groupby("horizon_minutes"):
        for metric in ["mfe_bps","mae_bps","close_bps"]:
            diff=g[(metric,"candidate_A")]-g[(metric,"control")]
            dates=g.date.unique(); boot=[]
            for _ in range(5000):
                sampled=rng.choice(dates,size=len(dates),replace=True); vals=[]
                for d in sampled: vals.extend(diff[g.date.to_numpy()==d].tolist())
                if vals: boot.append(float(np.mean(vals)))
            summaries.append({"horizon_minutes":int(h),"metric":metric,"pairs":int(len(g)),
                "dates":int(g.date.nunique()),"candidate_mean":float(g[(metric,"candidate_A")].mean()),
                "control_mean":float(g[(metric,"control")].mean()),"paired_difference":float(diff.mean()),
                "bootstrap_95ci_low":float(np.quantile(boot,.025)),
                "bootstrap_95ci_high":float(np.quantile(boot,.975))})
    pd.DataFrame(summaries).to_csv(OUT/"matched_control_summary.csv",index=False)
    # Explicit interval-overlap assertion.
    ints=sorted(selected_intervals)
    if any(ints[i][0]<ints[i-1][1] for i in range(1,len(ints))):
        raise RuntimeError("Selected forward outcome windows overlap")
    metadata={"experiment":"EXP-0059B","source_run_id":49125652559,
      "frozen_candidate_q20_bps":q20,"frozen_control_q40_bps":q40,
      "thresholds":thresholds,"eligible_candidate_rows":int((x.group=="candidate_A").sum()),
      "eligible_near_threshold_rows":int((x.group=="near_threshold_control").sum()),
      "matched_pairs":len(matched),"matched_dates":int(outcomes.date.nunique()),
      "features_matched":features,
      "matching":"same UTC date and same 6-hour block; nearest standardized Euclidean distance <=2.5; no replacement; q20-q40 controls; all candidate/control 60m outcome windows globally disjoint; exact overlap assertion passed",
      "outcomes":"observed one-second midpoint MFE/MAE/close at 15/30/60m; descriptive paths, not executable fills/P&L",
      "limitations":["Greedy matching is not randomized; residual confounding remains.",
      "Same 6-hour block is less restrictive than exact UTC hour; hour is reported.",
      "No direct liquidation feed or participant identity.",
      "Midpoint outcomes omit spread, fees, funding, queue, latency, market impact.",
      "October 21-31 was previously inspected, not pristine OOS.",
      "Small matched sample and nine descriptive metric/horizon comparisons; interpret confidence intervals cautiously."]}
    (OUT/"metadata.json").write_text(json.dumps(metadata,indent=2))
    print("EXP0059B_COMPLETE",json.dumps(metadata,indent=2),flush=True)
    print(pd.DataFrame(summaries).to_string(index=False),flush=True)
if __name__=="__main__": main()
