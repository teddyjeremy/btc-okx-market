#!/usr/bin/env python3
"""EXP-0038: lagged positioning x 5m aggressor flow/depth/acceptance study."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

PANEL=Path("input/btc_5m_full_market_time_panel.parquet")
OUT=Path("research-output/exp0038-positioning-flow-structure")
SPLIT_MS=int(pd.Timestamp("2026-10-21",tz="UTC").timestamp()*1000)
HORIZONS=(15,30,60,180)
PRE=["pre_vol","pre_spread","pre_ret6","pre_ret12","pre_atr","pre_bid10","pre_ask10","pre_ema21"]

def boot(d,seed,n=3000):
 a=np.asarray(d,float);a=a[np.isfinite(a)]
 if len(a)<8:return [None,None],None
 rng=np.random.default_rng(seed);b=np.array([rng.choice(a,len(a),replace=True).mean() for _ in range(n)])
 obs=a.mean();z=a-obs;null=np.array([rng.choice(z,len(z),replace=True).mean() for _ in range(n)])
 return [float(np.quantile(b,.025)),float(np.quantile(b,.975))],float((1+(np.abs(null)>=abs(obs)).sum())/(n+1))

def bh(p):
 p=np.asarray(p,float);q=np.full(len(p),np.nan);ix=np.where(np.isfinite(p))[0]
 if len(ix):
  order=ix[np.argsort(p[ix])];v=1.
  for k in range(len(order)-1,-1,-1):
   j=order[k];v=min(v,p[j]*len(order)/(k+1));q[j]=v
 return q

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 x=pd.read_parquet(PANEL).sort_values("close_ms").reset_index(drop=True)
 req=["close_ms","open","high","low","close","signed_flow","total_flow","spread_bps",
 "bid_depth_10_avg","ask_depth_10_avg","5m_ask_depth_10_avg_change_1_bars",
 "5m_bid_depth_10_avg_change_1_bars","5m_realized_vol_12_bars_bps","5m_ret_6_bars_bps",
 "5m_ret_12_bars_bps","5m_atr_14_bps","5m_ema_21_dist_bps",
 "oi_1h_oi_contracts_pct_change_1","ls_accounts_1h_long_short_account_ratio",
 "top_accounts_1h_top_trader_long_short_account_ratio","top_positions_1h_top_trader_long_short_position_ratio"]
 missing=[c for c in req if c not in x]
 if missing: raise RuntimeError(f"Missing panel fields: {missing}")
 if x.close_ms.duplicated().any():raise RuntimeError("Duplicate 5m timestamps")
 x["utc"]=pd.to_datetime(x.close_ms,unit="ms",utc=True);x["date"]=x.utc.dt.strftime("%Y-%m-%d")
 x["split"]=np.where(x.close_ms<SPLIT_MS,"oct01_20_development","oct21_31_previously_inspected")
 x["half_hour"]=x.utc.dt.hour*2+(x.utc.dt.minute>=30).astype(int)
 x["segment"]=x.close_ms.diff().fillna(300000).ne(300000).cumsum()
 flow=pd.to_numeric(x.signed_flow,errors="coerce");total=pd.to_numeric(x.total_flow,errors="coerce")
 x["aggressor"]=np.where(flow>0,"buyer",np.where(flow<0,"seller","flat"))
 x["flow_abs"]=flow.abs();x["progress_bps"]=np.sign(flow)*np.log(x.close/x.open)*10000
 ask=pd.to_numeric(x["5m_ask_depth_10_avg_change_1_bars"],errors="coerce")
 bid=pd.to_numeric(x["5m_bid_depth_10_avg_change_1_bars"],errors="coerce")
 x["opposing_depth_change_pct"]=np.where(flow>0,ask,np.where(flow<0,bid,np.nan))
 x["depth_response"]=np.where(x.opposing_depth_change_pct>0,"replenishing","not_replenishing")
 x["close_location"]=((x.close-x.low)/(x.high-x.low).replace(0,np.nan)).clip(0,1)
 x["acceptance"]=np.where(x.close_location>=.75,"close_near_directional_extreme",
  np.where(x.close_location<=.25,"close_away_from_directional_extreme","midrange_close"))
 # Position ratios are already joined by EXP-0014 using a conservative 1h publication lag.
 oi=pd.to_numeric(x.oi_1h_oi_contracts_pct_change_1,errors="coerce")
 allr=pd.to_numeric(x.ls_accounts_1h_long_short_account_ratio,errors="coerce")
 topa=pd.to_numeric(x.top_accounts_1h_top_trader_long_short_account_ratio,errors="coerce")
 topp=pd.to_numeric(x.top_positions_1h_top_trader_long_short_position_ratio,errors="coerce")
 x["oi_state"]=np.select([oi>0,oi<0],["oi_up","oi_down"],default="oi_flat_or_missing")
 x["account_divergence"]=np.log(topa.clip(lower=1e-9))-np.log(allr.clip(lower=1e-9))
 x["position_divergence"]=np.log(topp.clip(lower=1e-9))-np.log(topa.clip(lower=1e-9))
 x["account_state"]=np.select([x.account_divergence>0,x.account_divergence<0],
  ["top_accounts_more_long_tilted","top_accounts_less_long_tilted"],default="no_or_missing")
 x["position_state"]=np.select([x.position_divergence>0,x.position_divergence<0],
  ["top_positions_more_long_tilted","top_positions_less_long_tilted"],default="no_or_missing")
 # Past-only rolling quantiles, segmented at missing 5m bars.
 x["flow_q75"]=x.flow_abs.groupby(x.segment).transform(lambda s:s.shift(1).rolling(288,min_periods=96).quantile(.75))
 x["flow_q90"]=x.flow_abs.groupby(x.segment).transform(lambda s:s.shift(1).rolling(288,min_periods=96).quantile(.90))
 x["progress_q25"]=x.progress_bps.groupby(x.segment).transform(lambda s:s.shift(1).rolling(288,min_periods=96).quantile(.25))
 x["progress_q75"]=x.progress_bps.groupby(x.segment).transform(lambda s:s.shift(1).rolling(288,min_periods=96).quantile(.75))
 # Strong flow with weak progress = absorption/impact resistance proxy; strong aligned progress = acceptance.
 x["flow_class"]=np.select([x.flow_abs>=x.flow_q90,x.flow_abs>=x.flow_q75],
  ["extreme_flow","high_flow"],default="ordinary_flow")
 x["progress_class"]=np.select([x.progress_bps<=x.progress_q25,x.progress_bps>=x.progress_q75],
  ["weak_or_opposed_progress","strong_aligned_progress"],default="middle_progress")
 x["event_group"]=x.aggressor+"|"+x.flow_class+"|"+x.progress_class+"|"+x.depth_response+"|"+x.acceptance
 for c,s in {"pre_vol":"5m_realized_vol_12_bars_bps","pre_spread":"spread_bps","pre_ret6":"5m_ret_6_bars_bps",
 "pre_ret12":"5m_ret_12_bars_bps","pre_atr":"5m_atr_14_bps","pre_bid10":"bid_depth_10_avg",
 "pre_ask10":"ask_depth_10_avg","pre_ema21":"5m_ema_21_dist_bps"}.items():
  x[c]=x.groupby("segment")[s].shift(1)
 # Events are only high/extreme flow; controls exclude all such event bars.
 event_mask=x.flow_class.isin(["high_flow","extreme_flow"]) & x.progress_class.isin(["weak_or_opposed_progress","strong_aligned_progress"])
 events=x.loc[event_mask].copy()
 controls_pool=x.loc[~event_mask].copy()
 rows=[];skipped=0
 groups=["event_group","oi_state","account_state","position_state","split"]
 for e in events.itertuples(index=False):
  c=controls_pool[(controls_pool.date==e.date)&(controls_pool.half_hour==e.half_hour)&
    ((controls_pool.close_ms-e.close_ms).abs()>=600000)].dropna(subset=PRE)
  ep=pd.Series({k:getattr(e,k) for k in PRE},dtype=float)
  if c.empty or ep.isna().any():skipped+=1;continue
  mat=c[PRE].astype(float);joint=pd.concat([ep.to_frame().T,mat],ignore_index=True)
  med=joint.median();scale=(1.4826*(joint-med).abs().median()).replace(0,np.nan).fillna(joint.std()).replace(0,1).fillna(1)
  c=c.copy();c["distance"]=(((mat-ep)/scale)**2).mean(axis=1).pow(.5)
  chosen=c.sort_values(["distance","close_ms"]).head(3)
  for d in ("long","short"):
   for h in HORIZONS:
    col=f"{d}_exec_plus_2bps_stress_{h}m_bps"
    y=pd.to_numeric(pd.Series([getattr(e,col,None)]),errors="coerce").iloc[0]
    cy=pd.to_numeric(chosen[col],errors="coerce").dropna()
    if pd.isna(y) or cy.empty:continue
    rows.append({"event_ms":int(e.close_ms),"date":e.date,"split":e.split,"event_group":e.event_group,
      "oi_state":e.oi_state,"account_state":e.account_state,"position_state":e.position_state,
      "aggressor":e.aggressor,"flow_class":e.flow_class,"progress_class":e.progress_class,
      "depth_response":e.depth_response,"acceptance":e.acceptance,"direction":d,"horizon_min":h,
      "event_bps":float(y),"control_bps":float(cy.mean()),"difference_bps":float(y-cy.mean()),
      "n_controls":len(cy),"mean_match_distance":float(chosen.distance.mean()),
      "oi_change_pct":e.oi_1h_oi_contracts_pct_change_1,
      "account_divergence":e.account_divergence,"position_divergence":e.position_divergence,
      "progress_bps":e.progress_bps,"opposing_depth_change_pct":e.opposing_depth_change_pct,
      "close_location":e.close_location})
 p=pd.DataFrame(rows)
 if p.empty:raise RuntimeError("No matched event/control outcomes")
 p.to_csv(OUT/"matched_event_control_outcomes.csv",index=False)
 summary=[]
 for key,g in p.groupby(groups+["direction","horizon_min"],dropna=False):
  daily=g.groupby("date").difference_bps.mean();ci,pv=boot(daily,38000+len(summary))
  summary.append({**dict(zip(groups+["direction","horizon_min"],key)),"events":g.event_ms.nunique(),
   "active_dates":g.date.nunique(),"event_mean_bps":g.event_bps.mean(),"control_mean_bps":g.control_bps.mean(),
   "difference_bps":g.difference_bps.mean(),"median_difference_bps":g.difference_bps.median(),
   "event_win_rate_pct":(g.event_bps>0).mean()*100,"daily_ci95":ci,"p_value":pv})
 s=pd.DataFrame(summary);s["fdr_q_value"]=bh(s.p_value.to_numpy());s.to_csv(OUT/"matched_summary.csv",index=False)
 # Broad non-overlap sample: one event every 30m, selected globally.
 selected=[];last=-10**18
 for r in events.sort_values("close_ms").itertuples(index=False):
  if int(r.close_ms)-last>=30*60000:selected.append(int(r.close_ms));last=int(r.close_ms)
 non=p[p.event_ms.isin(set(selected))].copy();non.to_csv(OUT/"nonoverlap_30m_outcomes.csv",index=False)
 meta={"experiment":"EXP-0038 lagged hourly positioning x 5m aggressor flow, opposing depth and close acceptance",
  "panel_rows":len(x),"event_rows":len(events),"matched_event_rows":p.event_ms.nunique(),"matched_outcome_rows":len(p),
  "skipped_events":skipped,"nonoverlap_30m_event_rows":non.event_ms.nunique(),
  "hourly_positioning_coverage":{c:{"n":int(x[c].notna().sum()),"first":str(x.loc[x[c].notna(),"utc"].min()),"last":str(x.loc[x[c].notna(),"utc"].max())} for c in ["oi_1h_oi_contracts_pct_change_1","ls_accounts_1h_long_short_account_ratio","top_accounts_1h_top_trader_long_short_account_ratio","top_positions_1h_top_trader_long_short_position_ratio"]},
  "flow_thresholds":"Past-only 288 completed 5m bars (24h), minimum 96 observations, within contiguous segments.",
  "positioning_timing":"EXP-0014 one-hour conservative publication lag; missing pre-coverage values remain missing.",
  "matching":"Same UTC date and half-hour; up to three nearest non-event controls; >=10m separation; all pre-match features shifted one completed 5m bar.",
  "outcomes":"EXP-0014 spread-crossed +2bps stress 15/30/60/180m; not exact order-book replay or fills.",
  "split":"Oct1-20 development; Oct21-31 previously inspected, not pristine holdout.",
  "limitations":["OI/ratios are aggregate crowd measures, not identities or net directional exposure.",
  "Visible depth change cannot separate cancellations from executions or identify a market maker.",
  "Close location is a bar-level acceptance proxy, not proof of acceptance at a specific resting liquidity level.",
  "Forward outcomes overlap; matched controls may be reused; date-cluster bootstrap does not remove all dependence.",
  "No account-specific fees, funding cashflows, queue priority, latency, partial fills or market impact.",
  "No dedicated historical liquidation feed; liquidation/stop activity cannot be directly identified."]}
 (OUT/"metadata.json").write_text(json.dumps(meta,indent=2,default=str))
 print(json.dumps(meta,indent=2,default=str),flush=True)
if __name__=="__main__":main()
