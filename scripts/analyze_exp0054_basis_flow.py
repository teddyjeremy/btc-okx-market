#!/usr/bin/env python3
"""EXP-0054: mark/index basis extremes × aggressive flow, with disjoint controls."""
# Frozen preregistered thresholds and control rules; no post-result tuning.
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT=Path("input")
OUT=Path("research-output/exp0054-basis-flow")
HORIZONS=(15,30,60)
MAX_HORIZON_MIN=180  # frozen 3-hour event/control exclusion window
PRE_SOURCE={
 "pre_vol":"5m_realized_vol_12_bars_bps",
 "pre_ret":"5m_ret_6_bars_bps",
 "pre_spread":"spread_bps",
 "pre_bid10":"bid_depth_10_avg",
 "pre_ask10":"ask_depth_10_avg",
 "pre_atr":"5m_atr_14_bps",
 "pre_basis_z":"basis_z",
 "pre_flow_ratio":"flow_ratio",
}
PRE=list(PRE_SOURCE)

def bh(p):
 p=np.asarray(p,float); out=np.full(len(p),np.nan); ix=np.where(np.isfinite(p))[0]
 if not len(ix): return out
 order=ix[np.argsort(p[ix])]; m=len(order); last=1.0
 for k in range(m-1,-1,-1):
  last=min(last,p[order[k]]*m/(k+1)); out[order[k]]=last
 return out

def day_bootstrap(frame,seed,n=4000):
 d=frame[["utc_date","difference"]].dropna()
 a=d.groupby("utc_date").difference.mean().to_numpy(float)
 if len(a)<6:return [None,None],None
 rng=np.random.default_rng(seed)
 sims=np.array([rng.choice(a,len(a),replace=True).mean() for _ in range(n)])
 lo,hi=np.quantile(sims,[.025,.975])
 centered=a-a.mean()
 null=np.array([rng.choice(centered,len(centered),replace=True).mean() for _ in range(n)])
 p=(np.sum(np.abs(null)>=abs(a.mean()))+1)/(n+1)
 return [float(lo),float(hi)],float(p)

def windows_overlap(a0,a1,b0,b1):
 return a0 < b1 and b0 < a1

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 files=list(ROOT.rglob("btc_5m_panel_with_technical_indicators.parquet"))
 if len(files)!=1: raise RuntimeError(f"Expected one EXP-0020 indicator panel; found {len(files)}")
 x=pd.read_parquet(files[0]).sort_values("close_ms").reset_index(drop=True)
 required=["close_ms","mark_index_mark_index_premium_bps","signed_flow","total_flow",
           "spread_bps","bid_depth_10_avg","ask_depth_10_avg","5m_realized_vol_12_bars_bps",
           "5m_ret_6_bars_bps","5m_atr_14_bps"]
 # EXP-0014's attach_asof prefix is mark_index_; the original field is mark_index_premium_bps.
 basis_col="mark_index_mark_index_premium_bps"
 if basis_col not in x and "mark_index_premium_bps" in x: basis_col="mark_index_premium_bps"
 required[1]=basis_col
 missing=[c for c in required if c not in x]
 if missing: raise RuntimeError(f"Missing required basis/flow fields: {missing}")
 for h in HORIZONS:
  for side in ("long","short"):
   c=f"{side}_exec_plus_2bps_stress_{h}m_bps"
   if c not in x: raise RuntimeError(f"Missing outcome {c}")
 x["utc"]=pd.to_datetime(x.close_ms,unit="ms",utc=True)
 x["utc_date"]=x.utc.dt.strftime("%Y-%m-%d")
 x["tod_block"]=(x.utc.dt.hour//6).astype(int)
 x["split"]=np.where(x.utc.dt.day<21,"oct01_20_development","oct21_31_previously_inspected")
 x["segment"]=x.close_ms.diff().fillna(300000).ne(300000).cumsum()
 x[basis_col]=pd.to_numeric(x[basis_col],errors="coerce")
 # The reference distribution uses only preceding completed 5m observations.
 roll=x.groupby("segment")[basis_col]
 prior_mean=roll.transform(lambda s:s.rolling(288,min_periods=96).mean().shift(1))
 prior_std=roll.transform(lambda s:s.rolling(288,min_periods=96).std(ddof=0).shift(1))
 x["basis_z"]=(x[basis_col]-prior_mean)/prior_std.replace(0,np.nan)
 flow=pd.to_numeric(x.signed_flow,errors="coerce")
 total=pd.to_numeric(x.total_flow,errors="coerce")
 x["flow_ratio"]=flow/total.where(total>0)
 # Match only on completed information available before the decision bar.
 for name,src in PRE_SOURCE.items(): x[name]=x.groupby("segment")[src].shift(1)
 x["basis_change_15m_bps"]=x.groupby("segment")[basis_col].diff(3)
 # Four mutually exclusive event classes: premium sign × contemporaneous aggressor sign.
 raw=[]
 for i,r in x.iterrows():
  z=r.basis_z; f=r.flow_ratio
  if not np.isfinite(z) or not np.isfinite(f): continue
  if z>=1.5 and f>0: family="positive_basis_buy_flow"
  elif z>=1.5 and f<0: family="positive_basis_sell_flow"
  elif z<=-1.5 and f<0: family="negative_basis_sell_flow"
  elif z<=-1.5 and f>0: family="negative_basis_buy_flow"
  else: continue
  raw.append({"row":int(i),"close_ms":int(r.close_ms),"utc_date":r.utc_date,
   "tod_block":int(r.tod_block),"split":r.split,"event_family":family,
   "basis_premium_bps":float(r[basis_col]),"basis_z":float(z),
   "basis_change_15m_bps":float(r.basis_change_15m_bps) if np.isfinite(r.basis_change_15m_bps) else None,
   "flow_ratio":float(f),"signed_flow":float(r.signed_flow),"total_flow":float(r.total_flow)})
 ev=pd.DataFrame(raw)
 if ev.empty: raise RuntimeError("No basis-extreme × flow events; inspect coverage/units, do not relax thresholds")
 # Globally de-overlap all event families by the longest outcome horizon.
 kept=[]; last=-10**18
 for r in ev.sort_values("close_ms").itertuples(index=False):
  if r.close_ms-last>=MAX_HORIZON_MIN*60000:
   kept.append(r); last=r.close_ms
 ev=pd.DataFrame(kept).sort_values("close_ms").reset_index(drop=True)
 event_times=ev.close_ms.astype(int).tolist()
 # Reserve all event outcome windows before choosing any controls.
 reserved=[(t,t+MAX_HORIZON_MIN*60000,"event") for t in event_times]
 pairs=[]; skipped=[]; control_records=[]
 for eid,e in enumerate(ev.itertuples(index=False)):
  i=int(e.row); row=x.iloc[i]
  pre=row[PRE].astype(float)
  if pre.isna().any():
   skipped.append({"event_id":eid,"reason":"missing_pre_event_features"}); continue
  candidates=x[(x.utc_date==e.utc_date)&(x.tod_block==e.tod_block)&
    (x.close_ms.astype("int64")!=int(e.close_ms))].copy()
  candidates=candidates.dropna(subset=PRE)
  # Controls must have fully disjoint 180m forward windows from every event and
  # every already-selected control. No control timestamp is reused.
  ok=[]
  for cr in candidates.itertuples(index=False):
   t=int(cr.close_ms); end=t+MAX_HORIZON_MIN*60000
   if any(windows_overlap(t,end,a,b) for a,b,_ in reserved): continue
   ok.append(t)
  if not ok:
   skipped.append({"event_id":eid,"reason":"no_disjoint_control_window"}); continue
  cand=x[x.close_ms.isin(ok)].copy()
  mat=cand[PRE].astype(float)
  joint=pd.concat([pre.to_frame().T,mat],ignore_index=True)
  med=joint.median(); scale=(1.4826*(joint-med).abs().median()).replace(0,np.nan)
  scale=scale.fillna(joint.std()).replace(0,1).fillna(1)
  cand["distance"]=(((mat-pre)/scale)**2).mean(axis=1).pow(.5)
  # Select controls sequentially: reserve each immediately so the second
  # control for this event is also disjoint from the first control window.
  selected=[]
  for cr in cand.sort_values(["distance","close_ms"]).itertuples(index=False):
   ct=int(cr.close_ms); end=ct+MAX_HORIZON_MIN*60000
   if any(windows_overlap(ct,end,a,b) for a,b,_ in reserved): continue
   selected.append(cr)
   reserved.append((ct,end,"control"))
   control_records.append({"event_id":eid,"event_close_ms":int(e.close_ms),
    "control_close_ms":ct,"utc_date":e.utc_date,"event_family":e.event_family,
    "match_distance":float(cr.distance)})
   if len(selected)==2: break
  ctr=pd.DataFrame([r._asdict() for r in selected])
  if ctr.empty:
   skipped.append({"event_id":eid,"reason":"no_disjoint_control_window"}); continue
  for h in HORIZONS:
   for side in ("long","short"):
    target=f"{side}_exec_plus_2bps_stress_{h}m_bps"
    ey=pd.to_numeric(pd.Series([row[target]]),errors="coerce").iloc[0]
    cy=pd.to_numeric(ctr[target],errors="coerce").dropna()
    if pd.isna(ey) or cy.empty: continue
    pairs.append({"event_id":eid,"event_family":e.event_family,"side":side,
     "horizon_min":h,"split":e.split,"utc_date":e.utc_date,
     "event_close_ms":int(e.close_ms),"event_return_bps":float(ey),
     "control_return_bps":float(cy.mean()),"difference":float(ey-cy.mean()),
     "control_count":int(len(cy)),"mean_match_distance":float(ctr.distance.mean())})
 p=pd.DataFrame(pairs)
 if p.empty: raise RuntimeError("No matched outcomes; do not relax the preregistered rules")
 p.to_csv(OUT/"matched_event_control_outcomes.csv",index=False)
 ev.drop(columns=["row"]).to_csv(OUT/"basis_flow_events.csv",index=False)
 pd.DataFrame(control_records).to_csv(OUT/"control_timestamps.csv",index=False)
 pd.DataFrame(skipped).to_csv(OUT/"skipped_events.csv",index=False)
 rows=[]
 keys=["event_family","side","horizon_min","split"]
 for key,g in p.groupby(keys):
  ci,pv=day_bootstrap(g[["utc_date","difference"]],54000+len(rows))
  rows.append({**dict(zip(keys,key)),"events":int(g.event_id.nunique()),
   "active_dates":int(g.utc_date.nunique()),"event_mean_net_bps":float(g.event_return_bps.mean()),
   "event_median_net_bps":float(g.event_return_bps.median()),
   "event_win_rate_pct":float((g.event_return_bps>0).mean()*100),
   "control_mean_net_bps":float(g.control_return_bps.mean()),
   "paired_difference_bps":float(g.difference.mean()),
   "day_equal_weight_ci95":ci,"day_equal_weight_bootstrap_p":pv})
 summary=pd.DataFrame(rows); summary["bh_q"]=bh(summary.day_equal_weight_bootstrap_p.to_numpy())
 summary.to_csv(OUT/"summary.csv",index=False)
 coverage={"panel_rows":len(x),"basis_nonnull_rows":int(x[basis_col].notna().sum()),
  "basis_coverage_pct":float(x[basis_col].notna().mean()*100),
  "basis_col":basis_col,"first_close_utc":x.utc.min().isoformat(),
  "last_close_utc":x.utc.max().isoformat(),"raw_extreme_flow_events":len(raw),
  "deoverlapped_events":len(ev),"matched_events":int(p.event_id.nunique()),
  "matched_outcome_rows":len(p),"unique_control_timestamps":len(control_records),
  "split_counts":ev.groupby("split").size().to_dict(),
  "families":ev.event_family.value_counts().to_dict()}
 meta={"experiment":"EXP-0054 mark/index basis × aggressive flow",
  "input":"EXP-0020 artifact 16876401106; EXP-0014 causal 5m panel with mark/index premium",
  "basis_definition":"mark_close / index_close - 1, in bps; 1m source backward-as-of joined with 60s lag",
  "event_definition":"Trailing 288 completed 5m observations (minimum 96), prior-only rolling mean and population SD; event on z-score crossing +1.5 or -1.5 with contemporaneous completed-bar signed_flow/total_flow sign. Four mutually exclusive basis-sign × aggressor-sign classes.",
  "deoverlap":"Globally retain at most one event every 180 minutes across all classes.",
  "controls":"Same UTC date and 6-hour UTC block; up to two nearest on lagged prior-bar realised volatility, prior return, spread, bid/ask depth, ATR, prior basis z-score and prior flow ratio. Each 180m control window is disjoint from every event and every previously selected control window, including the second control selected for the same event. Control timestamps retained.",
  "outcomes":"Both long and short EXP-0014 approximate spread-crossing plus 2bps stress outcomes at 15/30/60m. Not a true order-level fill replay; fees not separately added.",
  "inference":"Equal-weight UTC-day paired differences; 4,000 day-cluster bootstrap draws; BH correction across all family × side × horizon × split cells.",
  "split":"Oct1-20 development; Oct21-31 previously inspected diagnostic slice, not pristine holdout. November is not used.",
  "limitations":["Mark/index premium is not a direct observation of arbitrage positions or trader identity.",
   "Aggressor sign is aggregate trade-flow direction, not participant identity or intent.",
   "The basis series is 1m and is lagged 60s into 5m decision bars.",
   "The inherited spread-crossing plus 2bps outcomes omit fees, queue priority, latency, depth-walk impact and partial fills.",
   "No direct historical liquidation feed exists; this study does not label any event as liquidation.",
   "The final eight hours of October 31 lack trade coverage; missing bars are excluded, not zero-filled.",
   "October 21–31 was previously inspected; this is discovery/diagnostic evidence, not independent validation."]}
 (OUT/"metadata.json").write_text(json.dumps({"coverage":coverage,**meta},indent=2))
 print(json.dumps({"coverage":coverage,**meta},indent=2),flush=True)
 print(summary.sort_values("bh_q").to_string(index=False),flush=True)

if __name__=="__main__": main()
