#!/usr/bin/env python3
"""EXP-0034 same-reference pre-distance matched event study."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

PANEL=Path("input/btc_5m_full_market_time_panel.parquet")
STATE=Path("input/bar_state_catalogue.parquet")
REFS=Path("input/reference_events.csv")
DIST=Path("input/reference_control_distances.csv")
OUT=Path("research-output/exp0034-distance-matched-sequence")
HORIZONS=(15,30,60,180)
PRE_SOURCE={
 "pre_vol":"5m_realized_vol_12_bars_bps",
 "pre_spread":"spread_bps",
 "pre_bid10":"bid_depth_10_avg",
 "pre_ask10":"ask_depth_10_avg",
 "pre_ret6":"5m_ret_6_bars_bps",
 "pre_ret12":"5m_ret_12_bars_bps",
 "pre_atr":"5m_atr_14_bps",
 "pre_range":"5m_range_position_24",
 "pre_ema21":"5m_ema_21_dist_bps",
}
PRE=list(PRE_SOURCE)

def bootstrap(daily,seed,n=5000):
 a=np.asarray(daily,dtype=float);a=a[np.isfinite(a)]
 if len(a)<8:return [None,None],None
 rng=np.random.default_rng(seed);b=np.empty(n)
 for i in range(n):b[i]=rng.choice(a,size=len(a),replace=True).mean()
 lo,hi=np.quantile(b,[.025,.975]);obs=float(a.mean());centered=a-obs
 null=np.empty(n)
 for i in range(n):null[i]=rng.choice(centered,size=len(centered),replace=True).mean()
 p=(np.sum(np.abs(null)>=abs(obs))+1)/(n+1)
 return [float(lo),float(hi)],float(p)

def bh(p):
 p=np.asarray(p,dtype=float);out=np.full(len(p),np.nan);ix=np.where(np.isfinite(p))[0]
 if not len(ix):return out
 order=ix[np.argsort(p[ix])];m=len(order);q=np.empty(m);prev=1.
 for k in range(m-1,-1,-1):
  prev=min(prev,p[order[k]]*m/(k+1));q[k]=prev
 out[order]=q;return out

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 x=pd.read_parquet(PANEL).sort_values("close_ms").reset_index(drop=True)
 if x.close_ms.duplicated().any():raise RuntimeError("Duplicate panel timestamps")
 state=pd.read_parquet(STATE)
 regime_cols=[c for c in state.columns if c.startswith("regime_")]
 if not regime_cols:raise RuntimeError("EXP-0031 state file has no regime labels")
 x=x.merge(state[["close_ms"]+regime_cols],on="close_ms",how="left",validate="one_to_one")
 x["utc"]=pd.to_datetime(x.close_ms,unit="ms",utc=True)
 x["bar_start_utc"]=pd.to_datetime(x.close_ms-300000,unit="ms",utc=True)
 x["utc_date"]=x.bar_start_utc.dt.strftime("%Y-%m-%d")
 x["split"]=np.where((x.close_ms-300000)<int(pd.Timestamp("2026-10-21",tz="UTC").timestamp()*1000),
  "oct01_20_development","oct21_31_previously_inspected")
 x["half_hour"]=x.bar_start_utc.dt.hour*2+(x.bar_start_utc.dt.minute>=30).astype(int)
 x["segment"]=x.close_ms.diff().fillna(300000).ne(300000).cumsum()
 for c,src in PRE_SOURCE.items():
  if src not in x:raise RuntimeError(f"Missing pre-match feature {src}")
  x[c]=x.groupby("segment")[src].shift(1)
 flow=pd.to_numeric(x.signed_flow,errors="coerce")
 x["aggressor_side"]=np.where(flow>0,"buyer_aggression",np.where(flow<0,"seller_aggression","no_signed_flow"))
 x["directional_progress_bps"]=np.sign(flow)*np.log(pd.to_numeric(x.close)/pd.to_numeric(x.open))*10000
 ask=pd.to_numeric(x["5m_ask_depth_10_avg_change_1_bars"],errors="coerce")
 bid=pd.to_numeric(x["5m_bid_depth_10_avg_change_1_bars"],errors="coerce")
 x["opposing_depth_change"]=np.where(flow>0,ask,np.where(flow<0,bid,np.nan))
 x["opposing_depth_state"]=np.where(x.opposing_depth_change>0,"replenishes", "not_replenishing")
 oi=pd.to_numeric(x["oi_1h_oi_contracts_pct_change_1"],errors="coerce")
 x["oi_state"]=np.where(oi>0,"oi_up",np.where(oi<0,"oi_down",np.where(oi==0,"oi_flat","oi_missing")))
 x["progress_state"]=np.where(x.directional_progress_bps>0,"with_aggressor","against_or_little_progress")
 x["regime_state"]=np.select(
  [x.get("regime_strong_up",False),x.get("regime_strong_down",False),x.get("regime_range_compression",False),x.get("regime_high_volatility",False)],
  ["strong_up","strong_down","range_compression","high_volatility"],default="mixed")
 # Use only public structural/profile references; oscillator and moving-average events are intentionally excluded.
 refs=pd.read_csv(REFS,usecols=["close_ms","reference","event","direction","distance_bps","pre_distance_bps","level","prior_touches_12"])
 distances=pd.read_csv(DIST,usecols=["close_ms","reference","pre_distance_bps"])
 refs["reference"]=refs.reference.astype(str)
 is_profile=refs.reference.str.startswith(("vp_1h_normal_","vp_4h_normal_","vp_24h_normal_"))
 is_structure=refs.reference.isin(["prev_day_high","prev_day_low","confirmed_pivot_high","confirmed_pivot_low"])
 refs=refs[(is_profile|is_structure)&refs.event.isin(["touch","failed_up","failed_down","cross_up","cross_down"])].copy()
 refs["reference_type"]=np.select(
  [refs.reference.str.contains("_vah_"),refs.reference.str.contains("_val_"),refs.reference.str.contains("_poc_"),
   refs.reference.eq("prev_day_high")|refs.reference.eq("prev_day_low"),
   refs.reference.str.startswith("confirmed_pivot")],
  ["profile_vah","profile_val","profile_poc","previous_day_extreme","confirmed_swing"],default="other")
 refs=refs[~((refs.reference_type=="profile_poc")&(refs.event!="touch"))].copy()
 refs["family"]=np.select(
  [refs.event.isin(["failed_up","failed_down"]),refs.event.isin(["cross_up","cross_down"])],
  ["failed_breakout","breakout_cross"],default="reference_touch")
 # Merge with the complete causal 5m state. Forward outcome columns are only used after labels/matches are fixed.
 ev=refs.merge(x,on="close_ms",how="inner",suffixes=("_ref",""))
 if ev.empty:raise RuntimeError("No structural/profile events joined to the panel")
 # Keep one closest structural reference per bar: failure outranks cross, which outranks touch.
 priority=ev.family.map({"failed_breakout":0,"breakout_cross":1,"reference_touch":2})
 ev["priority"]=priority
 ev=ev.sort_values(["close_ms","priority","distance_bps"],key=lambda s:s.abs() if s.name=="distance_bps" else s)
 ev=ev.drop_duplicates("close_ms",keep="first").copy()
 ev["event_group"]=ev.family+"|"+ev.direction+"|"+ev.reference_type
 ev["role_context"]=ev.aggressor_side+"|"+ev.progress_state+"|"+ev.opposing_depth_state+"|"+ev.oi_state
 event_cols=["close_ms","utc","utc_date","split","family","event","direction","reference","reference_type","level","distance_bps",
  "prior_touches_12","pre_distance_bps","level_drift_bps","event_group","role_context","regime_state","aggressor_side","progress_state","opposing_depth_state",
  "opposing_depth_change","signed_flow","total_flow","flow_imbalance","directional_progress_bps",
  "oi_1h_oi_contracts_pct_change_1","ls_accounts_1h_long_short_account_ratio",
  "top_accounts_1h_top_trader_long_short_account_ratio","top_positions_1h_top_trader_long_short_position_ratio",
  "funding_rate","mark_index_mark_index_premium_bps","5m_rsi_14","5m_atr_14_bps","pre_atr"]
 event_cols=[c for c in event_cols if c in ev]
 ev[event_cols].to_csv(OUT/"integrated_reference_events.csv",index=False)
 event_times=set(ev.close_ms.astype(int))
 candidate_groups={(d,h):g for (d,h),g in x.groupby(["utc_date","half_hour"],sort=False)}
 distance_by_ref={r:g[["close_ms","pre_distance_bps"]] for r,g in distances.groupby("reference",sort=False)}
 # Match to non-event controls only, same UTC date, half-hour and exact reference.
 pairs=[];skipped=[]
 for e in ev.itertuples(index=False):
  event_ms=int(e.close_ms)
  base=candidate_groups.get((e.utc_date,e.half_hour))
  if base is None:
   skipped.append({"close_ms":event_ms,"event_group":e.event_group,"reason":"no_same_date_half_hour_control_pool"});continue
  candidates=base[(~base.close_ms.isin(event_times))&((base.close_ms-event_ms).abs()>=600000)].copy()
  same_ref_dist=distance_by_ref.get(e.reference)
  candidates=candidates.merge(same_ref_dist,on="close_ms",how="inner")
  pre=pd.Series({c:getattr(e,c) for c in PRE},dtype=float)
  pre["pre_distance_bps"]=float(e.pre_distance_bps)
  caliper=max(10.0,0.25*float(e.pre_atr if np.isfinite(e.pre_atr) else 0.0))
  candidates=candidates[(candidates.pre_distance_bps-e.pre_distance_bps).abs()<=caliper].dropna(subset=PRE+["pre_distance_bps"]).copy()
  match_cols=PRE+["pre_distance_bps"]
  if candidates.empty or pre.isna().any():
   skipped.append({"close_ms":event_ms,"event_group":e.event_group,"reason":"no_same_reference_distance_matched_control_or_pre_features"});continue
  mat=candidates[match_cols].astype(float);joint=pd.concat([pre.to_frame().T,mat],ignore_index=True)
  med=joint.median();scale=(1.4826*(joint-med).abs().median()).replace(0,np.nan)
  scale=scale.fillna(joint.std()).replace(0,1).fillna(1)
  candidates["match_distance"]=(((mat-pre)/scale)**2).mean(axis=1).pow(.5)
  controls=candidates.sort_values(["match_distance","close_ms"]).head(3)
  for h in HORIZONS:
   col=f"{e.direction}_exec_plus_2bps_stress_{h}m_bps"
   y=pd.to_numeric(pd.Series([getattr(e,col,None)]),errors="coerce").iloc[0]
   if pd.isna(y):continue
   cy=pd.to_numeric(controls[col],errors="coerce").dropna()
   if cy.empty:continue
   pairs.append({"event_id":event_ms,"event_group":e.event_group,"family":e.family,"direction":e.direction,
    "reference":e.reference,"reference_type":e.reference_type,"role_context":e.role_context,"regime_state":e.regime_state,
    "split":e.split,"utc_date":e.utc_date,"horizon_min":h,"event_stress_bps":float(y),
    "control_mean_stress_bps":float(cy.mean()),"event_minus_control_bps":float(y-cy.mean()),
    "n_controls":int(len(cy)),"mean_match_distance":float(controls.match_distance.mean()),
    "event_pre_distance_bps":float(e.pre_distance_bps),"control_mean_pre_distance_bps":float(controls.pre_distance_bps.mean()),
    "abs_reference_distance_gap_bps":float(abs(controls.pre_distance_bps.mean()-e.pre_distance_bps))})
 p=pd.DataFrame(pairs)
 if p.empty:raise RuntimeError("No matched outcomes produced")
 p.to_csv(OUT/"matched_event_control_outcomes.csv",index=False)
 pd.DataFrame(skipped).to_csv(OUT/"skipped_event_audit.csv",index=False)
 groups=["event_group","family","direction","horizon_min","split"]
 rows=[]
 for key,g in p.groupby(groups):
  daily=g.groupby("utc_date").event_minus_control_bps.mean()
  ci,pv=bootstrap(daily.to_numpy(),51000+len(rows))
  rows.append({**dict(zip(groups,key)),"events":int(g.event_id.nunique()),"active_dates":int(g.utc_date.nunique()),
   "event_mean_bps":float(g.event_stress_bps.mean()),"control_mean_bps":float(g.control_mean_stress_bps.mean()),
   "event_minus_control_bps":float(g.event_minus_control_bps.mean()),"median_difference_bps":float(g.event_minus_control_bps.median()),
   "event_win_rate_pct":float((g.event_stress_bps>0).mean()*100),"daily_ci95":ci,"bootstrap_p_value":pv})
 summary=pd.DataFrame(rows);summary["fdr_q_value"]=bh(summary.bootstrap_p_value.to_numpy())
 summary.to_csv(OUT/"matched_summary.csv",index=False)
 # Compact participant-context decomposition; descriptive unless at least 8 independent dates.
 decomp=[]
 for key,g in p.groupby(["family","direction","horizon_min","split","regime_state","role_context"]):
  daily=g.groupby("utc_date").event_minus_control_bps.mean();ci,pv=bootstrap(daily.to_numpy(),61000+len(decomp))
  decomp.append({"family":key[0],"direction":key[1],"horizon_min":key[2],"split":key[3],"regime_state":key[4],
   "role_context":key[5],"events":int(g.event_id.nunique()),"active_dates":int(g.utc_date.nunique()),
   "event_mean_bps":float(g.event_stress_bps.mean()),"control_mean_bps":float(g.control_mean_stress_bps.mean()),
   "event_minus_control_bps":float(g.event_minus_control_bps.mean()),"daily_ci95":ci,"bootstrap_p_value":pv})
 pd.DataFrame(decomp).to_csv(OUT/"participant_context_decomposition.csv",index=False)
 meta={"experiment":"EXP-0034 same-reference pre-distance matched structural/profile event study",
  "panel_rows":int(len(x)),"reference_event_rows_after_filter":int(len(refs)),
  "unique_event_timestamps":int(ev.close_ms.nunique()),"matched_events":int(p.event_id.nunique()),
  "matched_outcome_rows":int(len(p)),"skipped_events":int(len(skipped)),
  "reference_filter":"1h/4h/24h normal-source volume profile references, previous-day high/low and confirmed swing high/low; touch/failed/cross only. Oscillator/EMA/Bollinger events excluded.",
  "event_priority":"failed breakout > breakout cross > touch; closest reference selected per 5m timestamp.",
  "matching":"Same UTC date/half-hour and exact reference identity; up to 3 controls >=10m away; exclude all event timestamps; pre-event feature matching plus same-reference pre-distance within max(10bps, 0.25x pre-event ATR). All features are prior-bar only.",
  "outcomes":"EXP-0014 directional spread-crossed +2bps stress return; not actual quote-side fills and excludes fees/funding cashflows.",
  "statistics":"Daily UTC bootstrap only when >=8 active dates; BH FDR across event group/direction/horizon/split family.",
  "oi_positioning":"Hourly context only; preserve missing coverage and source cadence. No intraminute inference.",
  "limitations":["October 21-31 previously inspected; not pristine holdout.",
   "No direct stop or liquidation feed and no identity-level participant attribution.",
   "Depth changes are replenishment proxies, not market-maker actions.",
   "Forward return outcomes are not executable fill paths; exact quote replay is a separate gate.",
   "No account fees, funding cashflows, queue, partial fills, latency or market impact."]}
 (OUT/"metadata.json").write_text(json.dumps(meta,indent=2))
 print(json.dumps(meta,indent=2),flush=True)

if __name__=="__main__":main()
