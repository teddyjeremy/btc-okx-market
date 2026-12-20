#!/usr/bin/env python3
"""EXP-0055 frozen UTC-hour liquidity and aggressive-flow impact study."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy.stats import t as student_t
import statsmodels.formula.api as smf
ROOT=Path("input")
OUT=Path("research-output/exp0055-hourly-study")
H=15
PRE={"lag_vol":"5m_realized_vol_12_bars_bps","lag_return":"5m_ret_6_bars_bps","lag_spread":"spread_bps","lag_bid10":"bid_depth_10_avg","lag_ask10":"ask_depth_10_avg","lag_atr":"5m_atr_14_bps"}
def bh(p):
 p=np.asarray(p,float); out=np.full(len(p),np.nan); ix=np.where(np.isfinite(p))[0]
 if not len(ix): return out
 order=ix[np.argsort(p[ix])]; m=len(order); last=1.
 for k in range(m-1,-1,-1):
  last=min(last,p[order[k]]*m/(k+1)); out[order[k]]=last
 return out
def main():
 OUT.mkdir(parents=True,exist_ok=True)
 fs=list(ROOT.rglob("btc_5m_panel_with_technical_indicators.parquet"))
 if len(fs)!=1: raise RuntimeError(f"Expected one EXP-0020 panel, found {len(fs)}")
 x=pd.read_parquet(fs[0]).sort_values("close_ms").reset_index(drop=True)
 long=f"long_exec_plus_2bps_stress_{H}m_bps"; short=f"short_exec_plus_2bps_stress_{H}m_bps"
 req=["close_ms","signed_flow","total_flow","spread_bps","bid_depth_10_avg","ask_depth_10_avg",*PRE.values(),long,short]
 miss=[c for c in req if c not in x]
 if miss: raise RuntimeError(f"Missing columns: {miss}")
 x["utc"]=pd.to_datetime(x.close_ms,unit="ms",utc=True); x["utc_hour"]=x.utc.dt.hour; x["utc_date"]=x.utc.dt.strftime("%Y-%m-%d")
 x["split"]=np.where(x.utc.dt.day<=20,"oct01_20_development","oct21_31_diagnostic")
 x["segment"]=x.close_ms.diff().fillna(300000).ne(300000).cumsum()
 for n,c in PRE.items(): x[n]=x.groupby("segment")[c].shift(1)
 total=pd.to_numeric(x.total_flow,errors="coerce"); x["flow_ratio"]=pd.to_numeric(x.signed_flow,errors="coerce")/total.where(total>0)
 x["flow_aligned_15m_bps"]=np.where(x.flow_ratio>0,pd.to_numeric(x[long],errors="coerce"),np.where(x.flow_ratio<0,pd.to_numeric(x[short],errors="coerce"),np.nan))
 denom=x.bid_depth_10_avg+x.ask_depth_10_avg
 x["depth_imbalance"]=(x.bid_depth_10_avg-x.ask_depth_10_avg)/denom.where(denom>0)
 desc=[]
 for split,g0 in x.groupby("split"):
  for hour,g in g0.groupby("utc_hour"):
   row={"split":split,"utc_hour":int(hour),"rows":len(g),"active_dates":g.utc_date.nunique()}
   for c in ["spread_bps","bid_depth_10_avg","ask_depth_10_avg","depth_imbalance","total_flow","flow_ratio","5m_realized_vol_12_bars_bps"]:
    v=pd.to_numeric(g[c],errors="coerce").dropna()
    row[c+"_median"]=float(v.median()) if len(v) else None
    row[c+"_q25"]=float(v.quantile(.25)) if len(v) else None
    row[c+"_q75"]=float(v.quantile(.75)) if len(v) else None
   desc.append(row)
 pd.DataFrame(desc).to_csv(OUT/"hourly_liquidity_descriptives.csv",index=False)
 results=[]
 for split,g0 in x.groupby("split"):
  g=g0.dropna(subset=["flow_aligned_15m_bps","flow_ratio",*PRE.keys(),"utc_date"]).copy()
  if g.utc_date.nunique()<6: raise RuntimeError(f"Insufficient date clusters for {split}")
  formula = "flow_aligned_15m_bps ~ C(utc_hour) + flow_ratio:C(utc_hour) + " + " + ".join(PRE.keys())
  fit=smf.ols(formula,data=g).fit(cov_type="cluster",cov_kwds={"groups":g.utc_date})
  cov=fit.cov_params()
  for h in range(24):
   term="flow_ratio" if h==0 else f"flow_ratio:C(utc_hour)[T.{h}]"
   if h==0:
    beta=float(fit.params["flow_ratio"]); se=float(fit.bse["flow_ratio"])
   else:
    beta=float(fit.params["flow_ratio"]+fit.params.get(term,0.0))
    var=float(cov.loc["flow_ratio","flow_ratio"]+cov.loc[term,term]+2*cov.loc["flow_ratio",term])
    se=float(np.sqrt(max(var,0)))
   z=beta/se if se>0 else np.nan; df=max(g.utc_date.nunique()-1,1)
   pv=float(2*student_t.sf(abs(z),df)) if np.isfinite(z) else np.nan
   crit=float(student_t.ppf(.975,df))
   results.append({"split":split,"utc_hour":h,"rows":len(g),"active_dates":g.utc_date.nunique(),"flow_slope_bps_per_ratio_unit":beta,"cluster_se":se,"ci95_low":beta-crit*se,"ci95_high":beta+crit*se,"p_value":pv,"r_squared":float(fit.rsquared)})
 res=pd.DataFrame(results); mask=res.split.eq("oct01_20_development"); res.loc[mask,"bh_q_primary_24_hours"]=bh(res.loc[mask,"p_value"].to_numpy())
 res.to_csv(OUT/"hourly_flow_impact_slopes.csv",index=False)
 complete=x.dropna(subset=["flow_aligned_15m_bps","flow_ratio",*PRE.keys()])
 meta={"experiment":"EXP-0055 UTC-hour liquidity and aggressive-flow impact","panel_rows":len(x),"complete_model_rows_by_split":complete.groupby("split").size().to_dict(),"primary":"Oct 1-20; 24 UTC-hour flow slopes; BH correction across 24 tests.","diagnostic":"Oct 21-31 previously inspected; not OOS.","model":"OLS flow-aligned approximate executable-direction 15m return on UTC-hour fixed effects, hour-specific current completed-bar flow_ratio slopes and lagged prior-bar realised volatility, prior return, spread, bid/ask depth and ATR. Standard errors clustered by UTC date.","outcome":"Long +2bps stress 15m outcome for positive flow; short +2bps stress 15m outcome for negative flow.","limitations":["Not order-level execution or net P&L; separate fees, queue, latency, depth-walk and partial fills omitted.","Associational, not causal; aggregate flow does not identify participant intent.","Top-10 depth is not hidden liquidity or total market liquidity.","UTC hour does not identify a session or institution.","Only contiguous 5m rows; no gap bridging or imputation.","October 21-31 previously inspected; November sealed."]}
 (OUT/"metadata.json").write_text(json.dumps(meta,indent=2)); print(json.dumps(meta,indent=2),flush=True); print(res.to_string(index=False),flush=True)
if __name__=="__main__": main()
