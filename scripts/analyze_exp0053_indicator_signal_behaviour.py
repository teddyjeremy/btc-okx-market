#!/usr/bin/env python3
"""EXP-0053: behavioural footprints around conventional indicator signal transitions."""
# Frozen October discovery run; do not tune thresholds after inspecting outcomes.
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT=Path("input")
OUT=Path("research-output/exp0053-indicator-signal-behaviour")
HORIZONS=(15,30,60,180)
INDICATORS={
 "rsi_overbought_entry":("ti_5m_rsi_14","cross_up_70"),
 "rsi_oversold_entry":("ti_5m_rsi_14","cross_down_30"),
 "rsi_overbought_exit":("ti_5m_rsi_14","cross_down_70"),
 "rsi_oversold_exit":("ti_5m_rsi_14","cross_up_30"),
 "stoch_overbought_entry":("ti_5m_stoch_k_14","cross_up_80"),
 "stoch_oversold_entry":("ti_5m_stoch_k_14","cross_down_20"),
 "stoch_overbought_exit":("ti_5m_stoch_k_14","cross_down_80"),
 "stoch_oversold_exit":("ti_5m_stoch_k_14","cross_up_20"),
 "macd_bullish_zero_cross":("ti_5m_macd_hist_12_26_9_bps","cross_up_0"),
 "macd_bearish_zero_cross":("ti_5m_macd_hist_12_26_9_bps","cross_down_0"),
 "bollinger_upper_break":("ti_5m_bb_20_2_pct_b","cross_up_1"),
 "bollinger_lower_break":("ti_5m_bb_20_2_pct_b","cross_down_0"),
 "bollinger_upper_reentry":("ti_5m_bb_20_2_pct_b","cross_down_1"),
 "bollinger_lower_reentry":("ti_5m_bb_20_2_pct_b","cross_up_0"),
}
PRE_SOURCE={
 "pre_vol":"5m_realized_vol_12_bars_bps",
 "pre_ret":"5m_ret_6_bars_bps",
 "pre_spread":"spread_bps",
 "pre_bid10":"bid_depth_10_avg",
 "pre_ask10":"ask_depth_10_avg",
 "pre_atr":"5m_atr_14_bps",
}
PRE=list(PRE_SOURCE)

def event_mask(s,rule):
 p=s.shift(1)
 if rule=="cross_up_70": return (p<70)&(s>=70)
 if rule=="cross_down_30": return (p>30)&(s<=30)
 if rule=="cross_down_70": return (p>=70)&(s<70)
 if rule=="cross_up_30": return (p<=30)&(s>30)
 if rule=="cross_up_80": return (p<80)&(s>=80)
 if rule=="cross_down_20": return (p>20)&(s<=20)
 if rule=="cross_down_80": return (p>=80)&(s<80)
 if rule=="cross_up_20": return (p<=20)&(s>20)
 if rule=="cross_up_0": return (p<=0)&(s>0)
 if rule=="cross_down_0": return (p>=0)&(s<0)
 if rule=="cross_up_1": return (p<=1)&(s>1)
 if rule=="cross_down_1": return (p>=1)&(s<1)
 raise ValueError(rule)

def bh(p):
 p=np.asarray(p,float);out=np.full(len(p),np.nan);ix=np.where(np.isfinite(p))[0]
 if not len(ix): return out
 order=ix[np.argsort(p[ix])];m=len(order);last=1.
 for k in range(m-1,-1,-1):
  last=min(last,p[order[k]]*m/(k+1));out[order[k]]=last
 return out

def day_bootstrap(values,seed,n=4000):
 d=pd.DataFrame(values).dropna()
 if d.empty:return [None,None],None
 a=d.groupby("utc_date").difference.mean().to_numpy(float)
 if len(a)<6:return [None,None],None
 rng=np.random.default_rng(seed)
 b=np.array([rng.choice(a,len(a),replace=True).mean() for _ in range(n)])
 lo,hi=np.quantile(b,[.025,.975])
 obs=a.mean();null=a-obs
 sims=np.array([rng.choice(null,len(null),replace=True).mean() for _ in range(n)])
 pv=(np.sum(np.abs(sims)>=abs(obs))+1)/(n+1)
 return [float(lo),float(hi)],float(pv)

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 files=list(ROOT.rglob("btc_5m_panel_with_technical_indicators.parquet"))
 if len(files)!=1: raise RuntimeError(f"Expected one EXP-0020 indicator panel; found {len(files)}")
 x=pd.read_parquet(files[0]).sort_values("close_ms").reset_index(drop=True)
 if x.close_ms.duplicated().any(): raise RuntimeError("Duplicate close_ms in indicator panel")
 required=list(PRE_SOURCE.values())
 for c in required:
  if c not in x: raise RuntimeError(f"Missing matching feature {c}")
 for c in [v[0] for v in INDICATORS.values()]:
  if c not in x: raise RuntimeError(f"Missing indicator {c}")
 for h in HORIZONS:
  for side in ("long","short"):
   c=f"{side}_exec_plus_2bps_stress_{h}m_bps"
   if c not in x: raise RuntimeError(f"Missing outcome {c}")
 x["utc"]=pd.to_datetime(x.close_ms,unit="ms",utc=True)
 x["utc_date"]=x.utc.dt.strftime("%Y-%m-%d")
 x["half_hour"]=x.utc.dt.hour*2+(x.utc.dt.minute>=30).astype(int)
 x["segment"]=x.close_ms.diff().fillna(300000).ne(300000).cumsum()
 for name,src in PRE_SOURCE.items(): x[name]=x.groupby("segment")[src].shift(1)
 x["split"]=np.where(x.utc.dt.day<21,"oct01_20_development","oct21_31_previously_inspected")
 events=[]
 for name,(col,rule) in INDICATORS.items():
  m=event_mask(pd.to_numeric(x[col],errors="coerce"),rule).fillna(False)
  for i in np.flatnonzero(m.to_numpy()):
   events.append({"row":int(i),"close_ms":int(x.close_ms.iloc[i]),"utc_date":x.utc_date.iloc[i],
    "half_hour":int(x.half_hour.iloc[i]),"event_family":name,"indicator_value":float(x[col].iloc[i]),
    "split":x.split.iloc[i]})
 ev=pd.DataFrame(events)
 if ev.empty: raise RuntimeError("No indicator transition events")
 # Deduplicate repeated transitions of the same family within 30 minutes.
 ev=ev.sort_values("close_ms")
 keep=[]
 for _,g in ev.groupby("event_family",sort=False):
  last=-10**18
  for r in g.itertuples(index=False):
   if r.close_ms-last>=1800000: keep.append(r);last=r.close_ms
 ev=pd.DataFrame(keep).sort_values("close_ms").reset_index(drop=True)
 # Controls are bars without any of the 14 frozen signal transitions.
 event_rows=set(ev.row.astype(int))
 all_event_times=set(ev.close_ms.astype(int))
 panel=x.copy()
 pairs=[];skips=[]
 for ei,e in enumerate(ev.itertuples(index=False)):
  i=int(e.row); row=panel.iloc[i]
  pre=row[PRE].astype(float)
  if pre.isna().any(): skips.append({"event_id":ei,"reason":"missing_pre_features"});continue
  cand=panel[(panel.utc_date==e.utc_date)&(panel.half_hour==e.half_hour)
    &(~panel.close_ms.isin(all_event_times))
    &((panel.close_ms-int(e.close_ms)).abs()>=600000)].copy()
  cand=cand.dropna(subset=PRE)
  if cand.empty: skips.append({"event_id":ei,"reason":"no_control_support"});continue
  mat=cand[PRE].astype(float)
  joint=pd.concat([pre.to_frame().T,mat],ignore_index=True)
  med=joint.median();scale=(1.4826*(joint-med).abs().median()).replace(0,np.nan)
  scale=scale.fillna(joint.std()).replace(0,1).fillna(1)
  cand["distance"]=(((mat-pre)/scale)**2).mean(axis=1).pow(.5)
  ctr=cand.sort_values(["distance","close_ms"]).head(3)
  for h in HORIZONS:
   for side in ("long","short"):
    target=f"{side}_exec_plus_2bps_stress_{h}m_bps"
    y=pd.to_numeric(pd.Series([row[target]]),errors="coerce").iloc[0]
    cy=pd.to_numeric(ctr[target],errors="coerce").dropna()
    if pd.isna(y) or cy.empty:continue
    pairs.append({"event_id":ei,"event_family":e.event_family,"side":side,"horizon_min":h,
     "split":e.split,"utc_date":e.utc_date,"event_return_bps":float(y),
     "control_return_bps":float(cy.mean()),"difference":float(y-cy.mean()),
     "controls":int(len(cy)),"match_distance":float(ctr.distance.mean())})
 p=pd.DataFrame(pairs)
 if p.empty: raise RuntimeError("No matched event-control outcomes")
 p.to_csv(OUT/"matched_event_control_outcomes.csv",index=False)
 ev.drop(columns=["row"]).to_csv(OUT/"signal_events.csv",index=False)
 pd.DataFrame(skips).to_csv(OUT/"skipped_events.csv",index=False)
 rows=[]
 groups=["event_family","side","horizon_min","split"]
 for key,g in p.groupby(groups):
  ci,pv=day_bootstrap(g[["utc_date","difference"]],80000+len(rows))
  rows.append({**dict(zip(groups,key)),"events":int(g.event_id.nunique()),
   "active_dates":int(g.utc_date.nunique()),"event_mean_net_bps":float(g.event_return_bps.mean()),
   "event_median_net_bps":float(g.event_return_bps.median()),"event_win_rate_pct":float((g.event_return_bps>0).mean()*100),
   "control_mean_net_bps":float(g.control_return_bps.mean()),"paired_difference_bps":float(g.difference.mean()),
   "paired_median_difference_bps":float(g.difference.median()),"day_cluster_ci95":ci,"bootstrap_p":pv})
 s=pd.DataFrame(rows);s["bh_q"]=bh(s.bootstrap_p.to_numpy());s.to_csv(OUT/"summary.csv",index=False)
 meta={"experiment":"EXP-0053 indicator signal-transition participant-footprint study",
  "input_artifact":"EXP-0020 artifact 16876401106; precomputed October panel",
  "panel_rows":len(x),"indicator_event_rows_after_dedup":len(ev),"matched_outcome_rows":len(p),
  "signal_definitions":{k:{"column":v[0],"transition":v[1]} for k,v in INDICATORS.items()},
  "controls":"Same UTC date and half-hour; non-signal bars; at least 10m from any event; nearest 3 on lagged realised volatility, prior return, spread, bid/ask depth and ATR.",
  "outcomes":"EXP-0020 executable-direction proxy: approximate spread crossing plus 2bps stress; not true order-level fills. Long and short reported separately.",
  "split":"Oct1-20 development; Oct21-31 previously inspected, not pristine holdout.",
  "limitations":["Indicator transitions are candidate watched-signal proxies, not proof that traders observed or acted on them.",
   "No individual or institution identity; no direct stop/liquidation placement.",
   "Matched controls and fixed-horizon outcomes are event-study diagnostics, not a portfolio replay.",
   "October only; one venue; multiple comparisons corrected with BH; October 21-31 was previously inspected.",
   "OI and positioning are not sampled at a frequency suitable for intrabar attribution and are not used to infer immediate reaction."]}
 (OUT/"metadata.json").write_text(json.dumps(meta,indent=2))
 print(json.dumps(meta,indent=2),flush=True)
 print(s.sort_values("bh_q").head(30).to_string(index=False),flush=True)

if __name__=="__main__": main()
