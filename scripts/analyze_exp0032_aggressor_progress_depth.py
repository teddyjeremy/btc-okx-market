#!/usr/bin/env python3
"""EXP-0032 causal aggressor-effort / price-progress / opposing-depth study."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

PANEL=Path("input/btc_5m_full_market_time_panel.parquet")
OUT=Path("research-output/exp0032-aggressor-progress-depth")
HORIZONS=(1,5,15,30,60,180)
FLOW_QS=(.75,.90)
PROGRESS_QS=(.25,.50)
DIRECTIONS=("long","short")
PRE_SOURCE={
 "pre_vol12":"5m_realized_vol_12_bars_bps",
 "pre_spread":"spread_bps",
 "pre_bid10":"bid_depth_10_avg",
 "pre_ask10":"ask_depth_10_avg",
 "pre_ret6":"5m_ret_6_bars_bps",
 "pre_ret12":"5m_ret_12_bars_bps",
 "pre_atr14":"5m_atr_14_bps",
 "pre_range24":"5m_range_position_24",
 "pre_ema21":"5m_ema_21_dist_bps",
 "pre_flow_z":"5m_flow_z_20",
 "pre_funding":"funding_rate",
 "pre_basis":"mark_index_mark_index_premium_bps",
}
PRE=list(PRE_SOURCE)

def past_q(s,q):
 return s.shift(1).rolling(288,min_periods=96).quantile(q)

def bootstrap(daily,seed,n=5000):
 a=np.asarray(daily,dtype=float); a=a[np.isfinite(a)]
 if len(a)<2:return [None,None],None
 rng=np.random.default_rng(seed); b=np.empty(n)
 for i in range(n): b[i]=rng.choice(a,size=len(a),replace=True).mean()
 lo,hi=np.quantile(b,[.025,.975])
 obs=float(a.mean())
 centered=a-obs
 null=np.empty(n)
 for i in range(n): null[i]=rng.choice(centered,size=len(centered),replace=True).mean()
 p=(np.sum(np.abs(null)>=abs(obs))+1)/(n+1)
 return [float(lo),float(hi)],float(p)

def bh(p):
 p=np.asarray(p,dtype=float); out=np.full(len(p),np.nan)
 ix=np.where(np.isfinite(p))[0]
 if not len(ix):return out
 order=ix[np.argsort(p[ix])]; m=len(order); q=np.empty(m); prev=1.0
 for k in range(m-1,-1,-1):
  rank=k+1; prev=min(prev,p[order[k]]*m/rank); q[k]=prev
 out[order]=q
 return out

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 x=pd.read_parquet(PANEL).sort_values("close_ms").reset_index(drop=True)
 if x.close_ms.duplicated().any():raise RuntimeError("Duplicate panel close_ms")
 x["utc"]=pd.to_datetime(x.close_ms,unit="ms",utc=True)
 x["utc_date"]=x.utc.dt.strftime("%Y-%m-%d")
 x["split"]=np.where(x.close_ms<int(pd.Timestamp("2026-10-21",tz="UTC").timestamp()*1000),
                     "oct01_20_development","oct21_31_previously_inspected")
 x["half_hour"]=x.utc.dt.hour*2+(x.utc.dt.minute>=30).astype(int)
 x["segment"]=x.close_ms.diff().fillna(300000).ne(300000).cumsum()
 for outcol,src in PRE_SOURCE.items():
  if src not in x:raise RuntimeError(f"Missing match feature {src}")
  x[outcol]=x.groupby("segment")[src].shift(1)
 flow=pd.to_numeric(x.signed_flow,errors="coerce")
 total=pd.to_numeric(x.total_flow,errors="coerce")
 x["flow_abs"]=flow.abs()
 x["flow_imbalance"]=flow/total.abs().replace(0,np.nan)
 x["aggressor_side"]=np.where(flow>0,"buyer_aggression",np.where(flow<0,"seller_aggression","unknown"))
 x["directional_progress_bps"]=np.sign(flow)*np.log(pd.to_numeric(x.close)/pd.to_numeric(x.open))*10000
 ask_change=pd.to_numeric(x["5m_ask_depth_10_avg_change_1_bars"],errors="coerce")
 bid_change=pd.to_numeric(x["5m_bid_depth_10_avg_change_1_bars"],errors="coerce")
 x["opposing_depth_change_pct"]=np.where(flow>0,ask_change,np.where(flow<0,bid_change,np.nan))
 x["opposing_depth_state"]=np.where(x.opposing_depth_change_pct>0,"opposing_depth_replenishes","opposing_depth_not_replenishing")
 x["progress_alignment"]=np.where(x.directional_progress_bps>0,"price_progress_with_aggressor","little_or_opposing_progress")
 oi=pd.to_numeric(x["oi_1h_oi_contracts_pct_change_1"],errors="coerce")
 x["oi_state"]=np.where(oi>0,"oi_up",np.where(oi<0,"oi_down",np.where(oi==0,"oi_flat","oi_missing")))
 x["flow_abs_q75"]=x.flow_abs.groupby(x.segment).transform(lambda s:past_q(s,.75))
 x["flow_abs_q90"]=x.flow_abs.groupby(x.segment).transform(lambda s:past_q(s,.90))
 x["progress_q25"]=x.directional_progress_bps.groupby(x.segment).transform(lambda s:past_q(s,.25))
 x["progress_q50"]=x.directional_progress_bps.groupby(x.segment).transform(lambda s:past_q(s,.50))

 # Save event-level diagnostic rows for audit, before any control matching.
 events=[]
 masks={}
 for fq in FLOW_QS:
  fcol="flow_abs_q75" if fq==.75 else "flow_abs_q90"
  for pq in PROGRESS_QS:
   pcol="progress_q25" if pq==.25 else "progress_q50"
   for side in ("buyer_aggression","seller_aggression"):
    for depth_state in ("opposing_depth_replenishes","opposing_depth_not_replenishing"):
     label=f"flow_q{int(fq*100)}_progress_q{int(pq*100)}_{side}_{depth_state}"
     mask=(x.flow_abs>=x[fcol])&(x.directional_progress_bps<=x[pcol])&(x.aggressor_side==side)&(x.opposing_depth_state==depth_state)
     mask=mask & x[fcol].notna() & x[pcol].notna() & x.directional_progress_bps.notna()
     masks[label]=mask.fillna(False)
     g=x.loc[mask,["close_ms","utc","utc_date","split","open","high","low","close","signed_flow","total_flow",
       "flow_imbalance","aggressor_side","directional_progress_bps","opposing_depth_change_pct","opposing_depth_state",
       "oi_1h_oi_contracts_pct_change_1","oi_state","funding_rate","mark_index_mark_index_premium_bps",
       "5m_realized_vol_12_bars_bps","5m_flow_z_20"]].copy()
     if len(g):
      g["event_group"]=label;g["flow_threshold_q"]=fq;g["progress_threshold_q"]=pq
      events.append(g)
 if not events:raise RuntimeError("No event groups formed")
 event_table=pd.concat(events,ignore_index=True).sort_values(["close_ms","event_group"])
 event_table.to_csv(OUT/"aggressor_progress_depth_events.csv",index=False)

 # Matched event/control outcomes. All match features are strictly prior-bar.
 pairs=[]; skipped=[]
 for label,mask in masks.items():
  ev=x.loc[mask].copy()
  for e in ev.itertuples(index=False):
   event_ms=int(e.close_ms)
   candidates=x[(x.utc_date==e.utc_date)&(x.half_hour==e.half_hour)&(~mask)
                &((x.close_ms-event_ms).abs()>=600000)].copy()
   candidates=candidates.dropna(subset=PRE)
   ev_pre=pd.Series({c:getattr(e,c) for c in PRE},dtype=float)
   if candidates.empty or ev_pre.isna().any():
    skipped.append({"event_group":label,"close_ms":event_ms,"reason":"no_control_support_or_pre_features"});continue
   mat=candidates[PRE].astype(float)
   joined=pd.concat([ev_pre.to_frame().T,mat],ignore_index=True)
   med=joined.median(axis=0)
   scale=(1.4826*(joined-med).abs().median(axis=0)).replace(0,np.nan)
   scale=scale.fillna(joined.std(axis=0)).replace(0,1).fillna(1)
   dist=(((mat-ev_pre)/scale)**2).mean(axis=1).pow(.5)
   candidates["match_distance"]=dist
   chosen=candidates.sort_values(["match_distance","close_ms"]).head(3)
   if chosen.empty:
    skipped.append({"event_group":label,"close_ms":event_ms,"reason":"no_selected_controls"});continue
   event_id=f"{label}|{event_ms}"
   for direction in DIRECTIONS:
    for h in HORIZONS:
     col=f"{direction}_exec_plus_2bps_stress_{h}m_bps"
     y=pd.to_numeric(pd.Series([getattr(e,col,None)]),errors="coerce").iloc[0]
     if pd.isna(y):continue
     cy=pd.to_numeric(chosen[col],errors="coerce").dropna()
     if cy.empty:continue
     pairs.append({
      "event_id":event_id,"event_group":label,"direction":direction,"horizon_min":h,
      "split":e.split,"utc_date":e.utc_date,"event_close_ms":event_ms,
      "aggressor_side":e.aggressor_side,"progress_alignment":e.progress_alignment,
      "opposing_depth_state":e.opposing_depth_state,"oi_state":e.oi_state,
      "event_stress_bps":float(y),"control_mean_stress_bps":float(cy.mean()),
      "event_minus_control_bps":float(y-cy.mean()),"n_controls":int(len(cy)),
      "mean_match_distance":float(chosen.match_distance.mean()),
      "control_close_ms":";".join(str(int(v)) for v in chosen.close_ms.tolist())
     })
 p=pd.DataFrame(pairs)
 if p.empty:raise RuntimeError("No matched outcomes")
 p.to_csv(OUT/"matched_outcomes.csv",index=False)
 pd.DataFrame(skipped).to_csv(OUT/"skipped_event_audit.csv",index=False)

 group_cols=["event_group","direction","horizon_min","split","oi_state"]
 def summarize(df,seed_offset):
  out=[]
  for key,g in df.groupby(group_cols,dropna=False):
   daily=g.groupby("utc_date").event_minus_control_bps.mean()
   ci,pval=bootstrap(daily.to_numpy(),seed_offset+len(out))
   out.append({**dict(zip(group_cols,key)),
    "matched_event_rows":int(g.event_id.nunique()),"paired_rows":int(len(g)),
    "active_dates":int(g.utc_date.nunique()),"event_mean_stress_bps":float(g.event_stress_bps.mean()),
    "control_mean_stress_bps":float(g.control_mean_stress_bps.mean()),
    "mean_event_minus_control_bps":float(g.event_minus_control_bps.mean()),
    "median_event_minus_control_bps":float(g.event_minus_control_bps.median()),
    "event_win_rate_pct":float((g.event_stress_bps>0).mean()*100),
    "daily_ci95":ci,"bootstrap_p_value":pval,
    "mean_controls_per_event":float(g.n_controls.mean())})
  return pd.DataFrame(out)
 summary=summarize(p,32000)
 for split in summary.split.unique():
  ix=summary.split.eq(split)
  summary.loc[ix,"fdr_q_value"]=bh(summary.loc[ix,"bootstrap_p_value"].to_numpy())
 summary.to_csv(OUT/"matched_summary.csv",index=False)

 # Non-overlap sensitivities, applied per event group.
 for mins,seed in [(30,33000),(180,34000)]:
  ids=set()
  for label,mask in masks.items():
   ev=x.loc[mask].sort_values("close_ms");last=-10**18
   for r in ev.itertuples(index=False):
    if int(r.close_ms)-last>=mins*60000:
     ids.add(f"{label}|{int(r.close_ms)}");last=int(r.close_ms)
  non=p[p.event_id.isin(ids)].copy()
  non.to_csv(OUT/f"nonoverlap_{mins}m_outcomes.csv",index=False)
  ns=summarize(non,seed)
  for split in ns.split.unique():
   ix=ns.split.eq(split);ns.loc[ix,"fdr_q_value"]=bh(ns.loc[ix,"bootstrap_p_value"].to_numpy())
  ns.to_csv(OUT/f"nonoverlap_{mins}m_summary.csv",index=False)

 meta={
  "experiment":"EXP-0032 aggressor effort, aggressor-aligned price progress and opposing depth response",
  "panel_rows":int(len(x)),"event_groups":list(masks),
  "event_group_counts":{k:int(v.sum()) for k,v in masks.items()},
  "unique_event_timestamps":int(event_table.close_ms.nunique()),
  "matched_event_ids":int(p.event_id.nunique()),"paired_outcome_rows":int(len(p)),
  "skipped_event_rows":int(len(skipped)),
  "rolling_thresholds":"Past-only 288-bar (24h) rolling quantiles; 96-bar minimum. Flow absolute-value q75/q90; aggressor-aligned progress q25/q50.",
  "depth_proxy":"Buyer aggression uses 5m ask 10-level average-depth pct change; seller aggression uses bid equivalent. Positive is replenishment proxy; nonpositive is not replenishing.",
  "matching":"Same UTC date/half-hour, up to three nearest controls, at least 10m separation. All match features shifted one completed 5m bar.",
  "pre_match_features":PRE_SOURCE,
  "oi_context":"Hourly OI percentage change is lagged and held as context; 441 source observations from Oct13. Missing earlier data is preserved.",
  "outcomes":"EXP-0014 spread-crossed +2bps stress returns at 1/5/15/30/60/180m; no fees/funding or exact quote-side replay.",
  "statistics":"Daily UTC cluster bootstrap and Benjamini-Hochberg FDR within each split; 30m and 180m non-overlap sensitivities.",
  "split":"Oct1-20 development; Oct21-31 previously inspected diagnostic, not pristine holdout.",
  "limitations":["Flow quantities remain native and are not converted.",
   "Visible depth changes cannot distinguish cancellations from executions or identify a specific liquidity provider.",
   "OI does not reveal whether new positions are long or short; no dedicated historical liquidation feed.",
   "Controls may be reused; daily bootstrap addresses date clustering but not every within-day dependency.",
   "No fees, funding cashflows, queue, partial fills, market impact or latency in forward return estimates.",
   "No private institutional identity or intent is observable."]
 }
 (OUT/"metadata.json").write_text(json.dumps(meta,indent=2))
 print(json.dumps(meta,indent=2),flush=True)

if __name__=="__main__":main()
