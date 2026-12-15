#!/usr/bin/env python3
"""EXP-0017: corrected conditional tests using high-coverage 5m-derived context."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

IN=Path("input/btc_5m_full_market_time_panel.parquet")
OUT=Path("research-output/exp0017-corrected-conditional-tests")
OUT.mkdir(parents=True,exist_ok=True)
HORIZONS=(30,60)
SIDES=("long","short")
DEV="development_oct01_20"
LATER="later_period_previously_inspected_oct21_31"
SPLITS=(DEV,LATER)
BOOT=500
SEED=170017
MIN_CELL=50
MIN_ACTIVE_DAYS=5

# 12 completed 5m returns = 1h; 48 completed 5m returns = 4h.
VOL="5m_realized_vol_12_bars_bps"
TREND={
  "one_hour_return":"5m_ret_12_bars_bps",
  "four_hour_return":"5m_ret_48_bars_bps",
}
POSITION=[
 "top_accounts_1h_top_trader_long_short_account_ratio",
 "top_positions_1h_top_trader_long_short_position_ratio",
 "positioning_top_position_vs_top_account_1h",
]
CONTEXT=[
 "5m_trend_efficiency_12",
 "1h_1h_realized_vol_24_bars_bps", # native 24h rolling volatility; sparse by design
 "1h_1h_trend_efficiency_24",      # native 24h trend efficiency; sparse by design
 "4h_4h_ret_3_bars_bps",            # native 12h return; sparse if 4h bars are interrupted
 "oi_1h_oi_contracts_pct_change_1",
 "5m_flow_imbalance_6_bars",
 "book_imbalance_1",
 "book_imbalance_10",
 "spread_bps",
]

def qedges(s):
 x=pd.to_numeric(s,errors="coerce").replace([np.inf,-np.inf],np.nan).dropna()
 if len(x)<MIN_CELL:return None
 v=x.quantile([.25,.75]).to_numpy(float)
 return v if len(np.unique(v))==2 else None

def labels(df,vol_edges,trend_edges,trend_col):
 v=pd.cut(df[VOL],[-np.inf,*vol_edges,np.inf],labels=["low_vol","mid_vol","high_vol"],include_lowest=True)
 t=pd.cut(df[trend_col],[-np.inf,*trend_edges,np.inf],labels=["down","neutral","up"],include_lowest=True)
 return v.astype(object).where(v.notna(),"missing"),t.astype(object).where(t.notna(),"missing")

def daily_sums(frame,dates,quartile_col=None):
 if quartile_col is None:
  x=frame.groupby("date").outcome.agg(["sum","count"]).reindex(dates,fill_value=0)
  return x[["sum","count"]].to_numpy().reshape(len(dates),1,2)
 x=frame.groupby(["date",quartile_col]).outcome.agg(["sum","count"]).unstack(quartile_col)
 out=[]
 for metric in ("sum","count"):
  out.append(x[metric].reindex(index=dates,columns=[1,3],fill_value=0).to_numpy())
 return np.stack(out,axis=2)

def boot_mean(frame,dates,rng):
 active=frame.date.nunique()
 if active<MIN_ACTIVE_DAYS:return (np.nan,np.nan,active)
 a=daily_sums(frame,dates)
 ix=rng.integers(0,len(dates),size=(BOOT,len(dates)))
 sums=a[ix,:,0].sum(axis=1); counts=a[ix,:,1].sum(axis=1)
 vals=np.divide(sums,counts,out=np.full(BOOT,np.nan),where=counts>0)
 vals=vals[np.isfinite(vals)]
 if len(vals)==0:return (np.nan,np.nan,active)
 return (*np.quantile(vals,[.025,.975]),active)

def boot_contrast(frame,dates,rng):
 f=frame[frame.quartile.isin([1,3])].copy()
 a=daily_sums(f,dates,"quartile")
 active1=int(f.loc[f.quartile==1,"date"].nunique())
 active3=int(f.loc[f.quartile==3,"date"].nunique())
 both=int(len(set(f.loc[f.quartile==1,"date"]) & set(f.loc[f.quartile==3,"date"])))
 if both<MIN_ACTIVE_DAYS:return (np.nan,np.nan,active1,active3,both)
 ix=rng.integers(0,len(dates),size=(BOOT,len(dates)))
 sums=a[ix,:,0].sum(axis=1); counts=a[ix,:,1].sum(axis=1)
 means=np.divide(sums,counts,out=np.full((BOOT,2),np.nan),where=counts>0)
 d=means[:,1]-means[:,0]; d=d[np.isfinite(d)]
 if not len(d):return (np.nan,np.nan,active1,active3,both)
 return (*np.quantile(d,[.025,.975]),active1,active3,both)

def summary(g,dates,rng):
 lo,hi,active=boot_mean(g,dates,rng)
 return {"n":len(g),"active_days":active,"mean_bps":float(g.outcome.mean()),
  "median_bps":float(g.outcome.median()),"win_rate_pct":float((g.outcome>0).mean()*100),
  "p10_bps":float(g.outcome.quantile(.10)),"p90_bps":float(g.outcome.quantile(.90)),
  "mean_ci95_low":None if not np.isfinite(lo) else float(lo),
  "mean_ci95_high":None if not np.isfinite(hi) else float(hi),
  "ci_reliable_day_count":bool(active>=MIN_ACTIVE_DAYS)}

def main():
 df=pd.read_parquet(IN)
 df["datetime_utc"]=pd.to_datetime(df.close_ms,unit="ms",utc=True)
 df["date"]=df.datetime_utc.dt.strftime("%Y-%m-%d")
 df["split"]=np.where(df.datetime_utc<pd.Timestamp("2026-10-21",tz="UTC"),DEV,LATER)
 required=[VOL,*TREND.values(),*POSITION,*CONTEXT]
 missing=[c for c in required if c not in df.columns]
 if missing:raise ValueError(f"Missing required features: {missing}")
 rng=np.random.default_rng(SEED)
 cut={"volatility_1h_from_5m":qedges(df.loc[df.split==DEV,VOL])}
 if cut["volatility_1h_from_5m"] is None:raise ValueError("Cannot establish development volatility cut points")
 cut["volatility_1h_from_5m"]=cut["volatility_1h_from_5m"].tolist()
 for name,col in TREND.items():
  e=qedges(df.loc[df.split==DEV,col])
  if e is None:raise ValueError(f"Cannot establish development thresholds for {col}")
  cut[name]=e.tolist()
 feature_edges={}
 for f in POSITION+CONTEXT:
  e=qedges(df.loc[df.split==DEV,f])
  if e is not None:feature_edges[f]=e.tolist()
 base=[];grad=[];daily=[]
 for trend_name,trend_col in TREND.items():
  w=df.copy()
  w["vol_regime"],w["trend_regime"]=labels(w,cut["volatility_1h_from_5m"],cut[trend_name],trend_col)
  for h in HORIZONS:
   for side in SIDES:
    target=f"{side}_exec_plus_2bps_stress_{h}m_bps"
    w["outcome"]=pd.to_numeric(w[target],errors="coerce")
    for split in SPLITS:
     dates=sorted(w.loc[w.split==split,"date"].unique())
     part=w[(w.split==split)&w.outcome.notna()&w.vol_regime.ne("missing")&w.trend_regime.ne("missing")].copy()
     for (vr,tr),g in part.groupby(["vol_regime","trend_regime"],observed=True):
      base.append({"trend_definition":trend_name,"horizon_min":h,"side":side,"split":split,
       "vol_regime":str(vr),"trend_regime":str(tr),**summary(g,dates,rng)})
      for d,gday in g.groupby("date"):
       daily.append({"trend_definition":trend_name,"horizon_min":h,"side":side,"split":split,
        "vol_regime":str(vr),"trend_regime":str(tr),"date":d,"n":len(gday),
        "mean_bps":float(gday.outcome.mean())})
     # Test one additional feature at a time inside each regime cell.
     for feature,edges in feature_edges.items():
      part["feature_value"]=pd.to_numeric(part[feature],errors="coerce")
      part["quartile"]=pd.cut(part.feature_value,[-np.inf,edges[0],edges[1],np.inf],
                               labels=[1,2,3],include_lowest=True)
      for (vr,tr),cell in part.groupby(["vol_regime","trend_regime"],observed=True):
       q=cell[cell.quartile.notna()].copy()
       q["quartile"]=q.quartile.astype(int)
       q1=q[q.quartile==1];q3=q[q.quartile==3]
       if not len(q1) or not len(q3):continue
       lo,hi,a1,a3,both=boot_contrast(q,dates,rng)
       grad.append({"trend_definition":trend_name,"feature":feature,"horizon_min":h,
        "side":side,"split":split,"vol_regime":str(vr),"trend_regime":str(tr),
        "q1_n":len(q1),"q3_n":len(q3),"q1_active_days":a1,"q3_active_days":a3,
        "shared_active_days":both,"q1_mean_bps":float(q1.outcome.mean()),
        "q3_mean_bps":float(q3.outcome.mean()),"q1_median_bps":float(q1.outcome.median()),
        "q3_median_bps":float(q3.outcome.median()),
        "q3_minus_q1_mean_bps":float(q3.outcome.mean()-q1.outcome.mean()),
        "contrast_ci95_low":None if not np.isfinite(lo) else float(lo),
        "contrast_ci95_high":None if not np.isfinite(hi) else float(hi),
        "adequate_cell_n":bool(min(len(q1),len(q3))>=MIN_CELL),
        "bootstrap_day_support_ok":bool(both>=MIN_ACTIVE_DAYS)})
 pd.DataFrame(base).to_csv(OUT/"volatility_trend_cells.csv",index=False)
 pd.DataFrame(grad).to_csv(OUT/"incremental_feature_gradients.csv",index=False)
 pd.DataFrame(daily).to_csv(OUT/"daily_cell_contributions.csv",index=False)
 meta={"experiment":"EXP-0017 corrected conditional indicator tests","input_rows":len(df),
  "horizons_min":list(HORIZONS),"sides":list(SIDES),"development":DEV,"replication":LATER,
  "replication_warning":"Oct21-31 previously inspected; not untouched OOS",
  "primary_volatility":"5m 12-bar realised volatility = approximately one hour; high-coverage completed 5m data",
  "primary_trend":{"one_hour":"5m 12-bar return","four_hour":"5m 48-bar return"},
  "native_higher_timeframe_features_in_secondary_tests":CONTEXT,
  "development_only_thresholds":cut,"feature_quartile_edges":feature_edges,
  "bootstrap":"UTC-day block bootstrap; 500 resamples; fixed seed 170017",
  "minimum_cell_n":MIN_CELL,"minimum_active_days_for_CI":MIN_ACTIVE_DAYS,
  "missing_features":missing,
  "target":"EXP-0014 spread-crossing estimate plus 2bps stress; excludes fees, funding cashflows, depth-aware slippage, queue priority, partial fills and latency",
  "limitations":"5m-origin outcomes overlap; bootstrap resamples UTC dates and cannot turn observations into independent trades; discovery only."}
 (OUT/"metadata.json").write_text(json.dumps(meta,indent=2))
 print(json.dumps({"base_cells":len(base),"feature_gradients":len(grad),
  "missing_features":missing,"thresholds":cut,"output":str(OUT)},indent=2),flush=True)
 if not base:raise ValueError("No base regime cells generated")

if __name__=="__main__":main()
