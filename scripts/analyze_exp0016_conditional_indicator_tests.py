#!/usr/bin/env python3
"""EXP-0016: pre-registered conditional tests of EXP-0015 indicator leads."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

IN = Path("input/btc_5m_full_market_time_panel.parquet")
OUT = Path("research-output/exp0016-conditional-indicator-tests")
OUT.mkdir(parents=True, exist_ok=True)
HORIZONS = (30, 60)
SIDES = ("long", "short")
SPLITS = ("development_oct01_20", "later_period_previously_inspected_oct21_31")
BOOTSTRAPS = 500
SEED = 160016
MIN_CELL_N = 50

VOL = "1h_1h_realized_vol_24_bars_bps"
TRENDS = {
    "1h_return": "1h_1h_ret_12_bars_bps",
    "4h_return": "4h_4h_ret_3_bars_bps",
}
POSITION = [
    "top_accounts_1h_top_trader_long_short_account_ratio",
    "top_positions_1h_top_trader_long_short_position_ratio",
    "positioning_top_position_vs_top_account_1h",
]
CONFIRM = [
    "oi_1h_oi_contracts_pct_change_1",
    "5m_flow_imbalance_6_bars",
    "book_imbalance_1",
    "book_imbalance_10",
    "spread_bps",
]

def thresholds(s, qs):
    x=pd.to_numeric(s,errors="coerce").replace([np.inf,-np.inf],np.nan).dropna()
    if len(x)<MIN_CELL_N: return None
    vals=x.quantile(qs).to_numpy(dtype=float)
    if len(set(vals)) != len(vals): return None
    return vals

def regime_labels(df, vol_edges, trend_edges, trend_name):
    v=df[VOL]
    t=df[trend_name]
    vol=pd.cut(v,[-np.inf,vol_edges[0],vol_edges[1],np.inf],labels=["low_vol","mid_vol","high_vol"],include_lowest=True)
    tr=pd.cut(t,[-np.inf,trend_edges[0],trend_edges[1],np.inf],labels=["down","neutral","up"],include_lowest=True)
    return vol.astype("object").fillna("missing"), tr.astype("object").fillna("missing")

def boot_mean_ci(frame, dates, rng):
    # Resample whole UTC dates, retaining within-day dependence.
    g=frame.groupby("date").outcome.agg(["sum","count"]).reindex(dates,fill_value=0)
    if g["count"].sum()==0: return (np.nan,np.nan)
    sums=g["sum"].to_numpy(); counts=g["count"].to_numpy(); nday=len(dates)
    ix=rng.integers(0,nday,size=(BOOTSTRAPS,nday))
    den=counts[ix].sum(axis=1)
    vals=np.divide(sums[ix].sum(axis=1),den,out=np.full(BOOTSTRAPS,np.nan),where=den>0)
    vals=vals[np.isfinite(vals)]
    if not len(vals): return (np.nan,np.nan)
    return tuple(np.quantile(vals,[.025,.975]))

def boot_q4_q1_ci(frame, dates, rng):
    piv=frame.pivot_table(index="date",columns="quartile",values="outcome",aggfunc=["sum","count"])
    sums=piv["sum"].reindex(index=dates,columns=[1,3],fill_value=0).to_numpy()
    counts=piv["count"].reindex(index=dates,columns=[1,4],fill_value=0).to_numpy()
    nday=len(dates); ix=rng.integers(0,nday,size=(BOOTSTRAPS,nday))
    s=sums[ix].sum(axis=1); c=counts[ix].sum(axis=1)
    m=np.divide(s,c,out=np.full_like(s,np.nan,dtype=float),where=c>0)
    d=m[:,1]-m[:,0]; d=d[np.isfinite(d)]
    if not len(d): return (np.nan,np.nan)
    return tuple(np.quantile(d,[.025,.975]))

def summarize_cell(g, dates, rng):
    n=len(g)
    if not n:
        return {"n":0,"mean_bps":None,"median_bps":None,"win_rate_pct":None,
                "p10_bps":None,"p90_bps":None,"mean_ci95_low":None,"mean_ci95_high":None}
    lo,hi=boot_mean_ci(g,dates,rng)
    return {"n":n,"mean_bps":float(g.outcome.mean()),"median_bps":float(g.outcome.median()),
            "win_rate_pct":float((g.outcome>0).mean()*100),
            "p10_bps":float(g.outcome.quantile(.10)),"p90_bps":float(g.outcome.quantile(.90)),
            "mean_ci95_low":float(lo),"mean_ci95_high":float(hi)}

def main():
    df=pd.read_parquet(IN)
    required=["close_ms",VOL,*TRENDS.values(),*POSITION,*CONFIRM]
    missing=[c for c in required if c not in df.columns]
    # Do not silently substitute unavailable features.
    available=[c for c in required if c in df.columns]
    df["datetime_utc"]=pd.to_datetime(df.close_ms,unit="ms",utc=True)
    df["date"]=df.datetime_utc.dt.strftime("%Y-%m-%d")
    df["split"]=np.where(df.datetime_utc<pd.Timestamp("2026-10-21",tz="UTC"),
        SPLITS[0],SPLITS[1])
    rng=np.random.default_rng(SEED)

    # Development-only cut points, subsequently frozen for both periods.
    cuts={}
    for name,col in {"volatility":VOL,**TRENDS}.items():
        if col not in df: continue
        q=thresholds(df.loc[df.split==SPLITS[0],col],[.25,.75])
        if q is not None: cuts[name]={"feature":col,"q25":float(q[0]),"q75":float(q[1])}
    if "volatility" not in cuts: raise ValueError("Insufficient development coverage for volatility thresholds")

    feature_cuts={}
    for feature in POSITION+CONFIRM:
        if feature in df:
            e=thresholds(df.loc[df.split==SPLITS[0],feature],[.25,.75])
            if e is not None: feature_cuts[feature]={"q25":float(e[0]),"q75":float(e[1])}
    regime_rows=[]; gradient_rows=[]; daily_rows=[]
    for trend_label,trend_col in TRENDS.items():
        if trend_label not in cuts: continue
        vol_edges=[cuts["volatility"]["q25"],cuts["volatility"]["q75"]]
        trend_edges=[cuts[trend_label]["q25"],cuts[trend_label]["q75"]]
        vol_lab,tr_lab=regime_labels(df,vol_edges,trend_edges,trend_col)
        work=df.copy(); work["vol_regime"]=vol_lab; work["trend_regime"]=tr_lab
        for h in HORIZONS:
          for side in SIDES:
            target=f"{side}_exec_plus_2bps_stress_{h}m_bps"
            if target not in work: raise ValueError(f"Missing target {target}")
            work["outcome"]=pd.to_numeric(work[target],errors="coerce")
            for split in SPLITS:
              part=work[(work.split==split)&work.outcome.notna()&work.vol_regime.ne("missing")&work.trend_regime.ne("missing")].copy()
              dates=sorted(work.loc[work.split==split,"date"].unique())
              for (vr,tr),g in part.groupby(["vol_regime","trend_regime"],observed=True):
                row={"trend_definition":trend_label,"horizon_min":h,"side":side,"split":split,
                     "vol_regime":str(vr),"trend_regime":str(tr),**summarize_cell(g,dates,rng)}
                regime_rows.append(row)
                d=g.groupby("date").outcome.agg(["count","mean"]).reset_index()
                for _,dr in d.iterrows():
                    daily_rows.append({"analysis":"regime_cell","trend_definition":trend_label,
                      "horizon_min":h,"side":side,"split":split,"vol_regime":str(vr),
                      "trend_regime":str(tr),"date":dr.date,"n":int(dr["count"]),
                      "mean_bps":float(dr["mean"])})
              # Add one positioning/confirmation variable at a time inside each regime cell.
              for feature in POSITION+CONFIRM:
                if feature not in part: continue
                devvals=pd.to_numeric(work.loc[work.split==SPLITS[0],feature],errors="coerce")
                edges=thresholds(devvals,[.25,.75])
                if edges is None: continue
                part["feature_value"]=pd.to_numeric(part[feature],errors="coerce")
                part["quartile"]=pd.cut(part.feature_value,[-np.inf,edges[0],edges[1],np.inf],
                                         labels=[1,2,3],include_lowest=True)
                for (vr,tr),cell in part.groupby(["vol_regime","trend_regime"],observed=True):
                    q=cell[cell.quartile.notna()].copy()
                    q["quartile"]=q.quartile.astype(int)
                    q1=q[q.quartile==1]; q4=q[q.quartile==3]
                    if len(q1)==0 or len(q4)==0: continue
                    diff=float(q4.outcome.mean()-q1.outcome.mean())
                    lo,hi=boot_q4_q1_ci(q[q.quartile.isin([1,3])].rename(columns={"quartile":"quartile"}),dates,rng)
                    gradient_rows.append({"trend_definition":trend_label,"feature":feature,
                      "horizon_min":h,"side":side,"split":split,"vol_regime":str(vr),
                      "trend_regime":str(tr),"q1_n":len(q1),"q4_n":len(q4),
                      "q1_mean_bps":float(q1.outcome.mean()),"q4_mean_bps":float(q4.outcome.mean()),
                      "q1_median_bps":float(q1.outcome.median()),"q4_median_bps":float(q4.outcome.median()),
                      "q4_minus_q1_mean_bps":diff,"contrast_ci95_low":float(lo),
                      "contrast_ci95_high":float(hi),
                      "adequate_cell_n":bool(min(len(q1),len(q4))>=MIN_CELL_N)})
    pd.DataFrame(regime_rows).to_csv(OUT/"volatility_trend_regime_cells.csv",index=False)
    pd.DataFrame(gradient_rows).to_csv(OUT/"positioning_and_confirmation_gradients.csv",index=False)
    pd.DataFrame(daily_rows).to_csv(OUT/"daily_regime_cell_contributions.csv",index=False)
    metadata={
      "experiment":"EXP-0016 conditional indicator tests",
      "input_rows":len(df),"horizons_min":list(HORIZONS),"sides":list(SIDES),
      "development_split":SPLITS[0],"replication_split":SPLITS[1],
      "replication_warning":"Oct21-31 previously inspected; not untouched OOS",
      "development_only_thresholds":cuts,"feature_quartile_thresholds":feature_cuts,"missing_predeclared_features":missing,
      "bootstrap":"UTC-day block bootstrap, 500 resamples, fixed seed 160016",
      "minimum_cell_n_for_flag":MIN_CELL_N,
      "feature_sets":{"positioning":POSITION,"confirmation":CONFIRM,"volatility":VOL,"trend":TRENDS},
      "target":"EXP-0014 spread-crossing estimate plus 2bps stress; excludes fees, funding cashflows, depth-aware slippage, queue priority, partial fills and latency",
      "limitations":"Overlapping 5m-origin forward outcomes; daily bootstrap preserves day clusters but does not create independent trades; discovery only."
    }
    (OUT/"metadata.json").write_text(json.dumps(metadata,indent=2))
    print(json.dumps({"rows":len(df),"regime_cells":len(regime_rows),
      "feature_gradients":len(gradient_rows),"missing_features":missing,
      "thresholds":cuts},indent=2),flush=True)
    if not regime_rows: raise ValueError("No regime cell results were produced")

if __name__=="__main__": main()
