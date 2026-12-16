#!/usr/bin/env python3
"""EXP-0030B: matched non-event controls and source-separated pre-event trade footprints."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

PANEL = Path("input/btc_5m_full_market_time_panel.parquet")
EVENTS = Path("input/reference_events.csv")
TRADES = Path("input/minute_price_source_aggregates.parquet")
OUT = Path("research-output/exp0030b-matched-source")
FEATURES = ["5m_realized_vol_12_bars_bps", "spread_bps", "bid_depth_10_avg",
            "ask_depth_10_avg", "5m_ret_1_bps", "5m_ret_6_bars_bps",
            "5m_range_position_12"]
HORIZONS = [5, 15, 30, 60, 180]
N_CONTROLS = 3
SEED = 30030

def family(ref):
    s=str(ref)
    if s.startswith("vp_"): return "volume_profile"
    if "pivot" in s: return "swing_pivot"
    if s.startswith("ema"): return "moving_average"
    if s.startswith("bb_"): return "bollinger"
    if s == "session_vwap": return "vwap"
    if s.startswith("prev_day"): return "previous_day"
    if s.startswith(("rsi", "stoch", "macd")): return "oscillator_or_macd"
    return "other"

def add_clock(d):
    d=d.copy()
    dt=pd.to_datetime(d.close_ms,unit="ms",utc=True)
    d["utc_date"]=dt.dt.strftime("%Y-%m-%d")
    d["bucket_30m"]=(dt.dt.hour*60+dt.dt.minute)//30
    return d

def robust_scale(a):
    med=np.nanmedian(a,axis=0)
    mad=np.nanmedian(np.abs(a-med),axis=0)*1.4826
    mad=np.where(np.isfinite(mad)&(mad>1e-9),mad,1.0)
    return med,mad

def day_bootstrap(g, value, reps=10000, seed=30030):
    x=g.dropna(subset=[value]).copy()
    days=x.utc_date.unique()
    if len(days)<2: return {"days":int(len(days)),"ci_low":None,"ci_high":None}
    rng=np.random.default_rng(seed)
    vals=[]
    groups={d:x.loc[x.utc_date.eq(d),value].to_numpy(float) for d in days}
    for _ in range(reps):
        chosen=rng.choice(days,size=len(days),replace=True)
        z=np.concatenate([groups[d] for d in chosen])
        if len(z): vals.append(float(np.mean(z)))
    return {"days":int(len(days)),"ci_low":float(np.quantile(vals,.025)),
            "ci_high":float(np.quantile(vals,.975))}

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    panel=pd.read_parquet(PANEL).sort_values("close_ms").reset_index(drop=True)
    events=pd.read_csv(EVENTS,low_memory=False)
    trades=pd.read_parquet(TRADES)
    required={"close_ms","close","high","low","spread_bps","bid_depth_10_avg","ask_depth_10_avg"}
    missing=required-set(panel.columns)
    if missing: raise ValueError(f"Panel missing required fields: {sorted(missing)}")
    if events.close_ms.duplicated().all(): pass
    panel["close_ms"]=pd.to_numeric(panel.close_ms,errors="raise").astype("int64")
    events["close_ms"]=pd.to_numeric(events.close_ms,errors="raise").astype("int64")
    panel=add_clock(panel)
    events=add_clock(events)
    # Match strictly pre-event market state: the previous completed 5m row only.
    p=panel.copy()
    p["prev_close_ms"]=p.close_ms.shift(1)
    for c in FEATURES:
        if c in p: p["pre_"+c]=p[c].shift(1)
    p["pre_return_5m_bps"]=np.log(p.close.shift(1).astype(float)/p.close.shift(2).astype(float))*10000
    p["pre_range_5m_bps"]=(p.high.shift(1).astype(float)-p.low.shift(1).astype(float))/p.close.shift(1).astype(float)*10000
    feature_cols=["pre_"+c for c in FEATURES if c in p]
    feature_cols += ["pre_return_5m_bps","pre_range_5m_bps"]
    # Exclude the event bar and its immediately adjacent 5m bars for the same exact reference.
    # The first support audit showed that a 5-bar exclusion removed every eligible control
    # in each date/30m stratum. This one-bar window is a pre-outcome design amendment; report it explicitly.
    t=p.close_ms.to_numpy(dtype=np.int64)
    near_by_ref={}
    for ref, group in events.groupby("reference"):
        event_times=np.sort(group.close_ms.astype("int64").unique())
        pos=np.searchsorted(event_times,t)
        near=np.zeros(len(p),dtype=bool)
        for delta in (-1,0,1):
            ix=pos+delta
            valid=(ix>=0)&(ix<len(event_times))
            near[valid] |= np.abs(event_times[ix[valid]]-t[valid])<=1*300000
        near_by_ref[str(ref)]=near
    # Event candidates and controls must have identical UTC date and 30m bucket.
    event_rows=events.drop_duplicates(["close_ms","reference","event","direction"]).copy()
    event_rows["family"]=event_rows.reference.map(family)
    merged=event_rows.merge(p[["close_ms","utc_date","bucket_30m"]+feature_cols],
                            on=["close_ms","utc_date","bucket_30m"],how="left",validate="many_to_one")
    valid_features=p[feature_cols].notna().all(axis=1).to_numpy()
    matches=[]
    support_rows=[]
    # Pre-index controls by reference/date/time bucket to avoid repeatedly scanning
    # the full panel for every event label.
    controls_by_key={}
    for ref, near in near_by_ref.items():
        eligible=p.loc[(~near)&valid_features]
        for (day,bucket), group in eligible.groupby(["utc_date","bucket_30m"],sort=False):
            controls_by_key[(ref,day,int(bucket))]=group
    # Match within same UTC date and 30-minute bucket; strictly pre-event features only.
    for _,e in merged.iterrows():
        key=(str(e.reference),e.utc_date,int(e.bucket_30m))
        pool=controls_by_key.get(key)
        if pool is None or pool.empty:
            support_rows.append({"event_close_ms":int(e.close_ms),"reference":e.reference,"event":e.event,"direction":e.direction,"utc_date":e.utc_date,"bucket_30m":int(e.bucket_30m),"eligible_controls":0,"status":"no_pool"})
            continue
        pool=pool[np.abs(pool.close_ms.astype("int64")-int(e.close_ms))>1*300000]
        if pool.empty:
            support_rows.append({"event_close_ms":int(e.close_ms),"reference":e.reference,"event":e.event,"direction":e.direction,"utc_date":e.utc_date,"bucket_30m":int(e.bucket_30m),"eligible_controls":0,"status":"excluded_nearby"})
            continue
        cols=feature_cols
        evv=e[cols].to_numpy(dtype=float)
        if not np.isfinite(evv).all():
            support_rows.append({"event_close_ms":int(e.close_ms),"reference":e.reference,"event":e.event,"direction":e.direction,"utc_date":e.utc_date,"bucket_30m":int(e.bucket_30m),"eligible_controls":len(pool),"status":"event_features_missing"})
            continue
        support_rows.append({"event_close_ms":int(e.close_ms),"reference":e.reference,"event":e.event,"direction":e.direction,"utc_date":e.utc_date,"bucket_30m":int(e.bucket_30m),"eligible_controls":len(pool),"status":"matched_pool_available"})
        arr=pool[cols].to_numpy(dtype=float)
        med,mad=robust_scale(np.vstack([arr,evv]))
        dist=np.sqrt(np.nanmean(((arr-evv)/mad)**2,axis=1))
        order=np.argsort(dist)[:N_CONTROLS]
        for rank,j in enumerate(order,1):
            row=pool.iloc[int(j)]
            matches.append({"event_close_ms":int(e.close_ms),"control_close_ms":int(row.close_ms),
                "reference":e.reference,"family":e.family,"event":e.event,"direction":e.direction,
                "control_rank":rank,"match_distance":float(dist[j]),"utc_date":e.utc_date,
                "bucket_30m":int(e.bucket_30m)})
    m=pd.DataFrame(matches)
    pd.DataFrame(support_rows).to_csv(OUT/"control_support_diagnostic.csv",index=False)
    if m.empty:
        # Preserve the failed matching result and continue the independent source-footprint
        # measurement. No matched outcome claim is made when control support is absent.
        m=pd.DataFrame(columns=["event_close_ms","control_close_ms","reference","family","event","direction","control_rank","match_distance","utc_date","bucket_30m"])
    # Attach directional event and control outcomes from the same full-market panel.
    outcomes={}
    for h in HORIZONS:
        for side in ("long","short"):
            col=f"{side}_exec_plus_2bps_stress_{h}m_bps"
            if col in panel: outcomes[col]=panel.set_index("close_ms")[col]
    for col,s in outcomes.items():
        m["event_"+col]=m.event_close_ms.map(s)
        m["control_"+col]=m.control_close_ms.map(s)
        m["diff_"+col]=m["event_"+col]-m["control_"+col]
    # Source-separated normal public trades and RPI. Aggregate the five completed minutes before each close.
    need={"minute_ms","source","trade_count","qty_native","buy_qty_native","sell_qty_native"}
    if not need.issubset(trades.columns): raise ValueError(f"Trade aggregate schema mismatch: {list(trades.columns)}")
    trades=trades[trades.source.astype(str).isin(["0","1"])].copy()
    trades["source"]=trades.source.astype(str)
    trades=trades.groupby(["minute_ms","source"],as_index=False)[["trade_count","qty_native","buy_qty_native","sell_qty_native"]].sum()
    # Prefix sums make every rolling five-minute query O(log n), not a full 12.25m-row rescan.
    src_arrays={}
    for source in ("0","1"):
        z=trades[trades.source.eq(source)].sort_values("minute_ms").reset_index(drop=True)
        times=z.minute_ms.to_numpy(dtype=np.int64)
        pref={col:np.r_[0.0,z[col].to_numpy(dtype=float).cumsum()] for col in
              ("trade_count","qty_native","buy_qty_native","sell_qty_native")}
        src_arrays[source]=(times,pref)
    src_rows=[]
    source_frames=[("event",event_rows,"close_ms")]
    if not m.empty: source_frames.append(("control",m,"control_close_ms"))
    for label, frame, timecol in source_frames:
        unique=np.sort(frame[timecol].dropna().astype("int64").unique())
        for ts in unique:
            for source in ("0","1"):
                times,pref=src_arrays[source]
                left=int(np.searchsorted(times,ts-300000,side="left"))
                right=int(np.searchsorted(times,ts,side="left"))
                sums={col:float(pref[col][right]-pref[col][left]) for col in pref}
                buy=sums["buy_qty_native"]; sell=sums["sell_qty_native"]
                src_rows.append({"kind":label,"close_ms":int(ts),"source":source,
                    "trade_count":int(sums["trade_count"]),"qty_native":sums["qty_native"],
                    "buy_qty_native":buy,"sell_qty_native":sell,"delta_native":buy-sell,
                    "delta_fraction":(buy-sell)/(buy+sell) if buy+sell>0 else np.nan})
    src=pd.DataFrame(src_rows)
    # Pair source footprints by event/control pair; controls may be reused, retain pair-level weighting.
    src.to_csv(OUT/"source_separated_5m_windows.csv",index=False)
    event_src=src[src.kind.eq("event")].merge(event_rows[["close_ms","family","reference","event","direction"]].drop_duplicates(),left_on="close_ms",right_on="close_ms",how="left")
    event_src.groupby(["family","reference","event","direction","source"],dropna=False,as_index=False).agg(
        event_labels=("close_ms","count"),windows=("close_ms","nunique"),trade_count_mean=("trade_count","mean"),
        qty_native_mean=("qty_native","mean"),delta_native_mean=("delta_native","mean"),
        delta_fraction_median=("delta_fraction","median")).to_csv(OUT/"source_footprints_by_event.csv",index=False)
    m.to_csv(OUT/"matched_event_control_pairs.csv",index=False)
    summary=[]
    for (fam,evtype,direction),g in m.groupby(["family","event","direction"]):
        for h in HORIZONS:
            col=f"diff_{direction}_exec_plus_2bps_stress_{h}m_bps"
            if col not in g: continue
            z=g.dropna(subset=[col])
            if z.empty: continue
            summary.append({"family":fam,"event":evtype,"direction":direction,"horizon_min":h,
                "matched_pairs":len(z),"mean_event_minus_control_bps":float(z[col].mean()),
                "median_event_minus_control_bps":float(z[col].median()),
                "positive_fraction":float((z[col]>0).mean()),
                "daily_bootstrap":day_bootstrap(z,col,seed=SEED+h)})
    pd.DataFrame(summary,columns=["family","event","direction","horizon_min","matched_pairs","mean_event_minus_control_bps","median_event_minus_control_bps","positive_fraction","daily_bootstrap"]).to_csv(OUT/"matched_outcome_summary.csv",index=False)
    # Footprint summary by source and matched/unmatched status. RPI is never merged into source 0.
    src_summary=src.groupby(["kind","source"],as_index=False).agg(
        windows=("close_ms","nunique"),trade_count=("trade_count","mean"),
        qty_native_mean=("qty_native","mean"),delta_native_mean=("delta_native","mean"),
        delta_fraction_median=("delta_fraction","median"))
    src_summary.to_csv(OUT/"source_separated_summary.csv",index=False)
    support=pd.DataFrame(support_rows)
    meta={"experiment":"EXP-0030B","panel_rows":len(panel),"event_rows":len(event_rows),
        "support_rows":len(support_rows),"support_status_counts":support.status.value_counts().to_dict() if not support.empty else {},
        "matched_pairs":len(m),"unique_event_times_matched":int(m.event_close_ms.nunique()),
        "control_unique_times":int(m.control_close_ms.nunique()),
        "panel_first_close_utc":str(pd.to_datetime(panel.close_ms.min(),unit="ms",utc=True)),
        "panel_last_close_utc":str(pd.to_datetime(panel.close_ms.max(),unit="ms",utc=True)),
        "features_used_strictly_before_event":feature_cols,
        "matching":"same UTC date and 30-minute bucket; up to 3 nearest non-event controls; control bars excluded within 1 bar of the same exact reference; standardized distance on strictly prior 5m features; no event-bar flow or outcome used",
        "trade_window":"five completed one-minute buckets immediately before the 5m close; source 0 normal public trades and source 1 RPI kept separate; native quantities",
        "caveats":["Observational matching cannot remove unobserved confounding.",
          "Events overlap and multiple labels may share a timestamp; pair-level rows are not independent.",
          "The outcome columns are spread-crossing estimates plus 2bps stress, not actual fills; no fees, funding, queue, latency, partial fills, or market impact.",
          "Do not interpret source 1 as ordinary public taker flow or infer participant identity.",
          "October 21-31 is not an untouched holdout; final eight hours of October are absent.",
          "If match support is inadequate, retain the reported low match rate; do not loosen matching post hoc."]}
    (OUT/"coverage_and_method.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps(meta,indent=2),flush=True)
    print("SOURCE SUMMARY\n",src_summary.to_string(index=False),flush=True)
    print("MATCHED SUMMARY ROWS",len(summary),flush=True)

if __name__=="__main__": main()
