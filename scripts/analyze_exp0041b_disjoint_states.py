#!/usr/bin/env python3
"""EXP-0041B: disjoint aggregate L2 change states under aggressive flow.

October-only diagnostic. Separates add-only, reduce-only and mixed seconds;
uses null-centred date-cluster bootstrap inference and reports event/control
win rates separately. Cumulative 10bps band changes remain aggregate proxies.
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd

BOOK_DIR=Path("book-artifact")
FLOW_ROOT=Path("flow-artifact")
OUT=Path("research-output/exp0041b")
BAND=10
HORIZONS=(5,15,30,60,300)
SPLIT_SEC=int(pd.Timestamp("2026-10-21",tz="UTC").timestamp())
BOOT=5000
SEED=41042

def load_book():
    files=sorted(BOOK_DIR.rglob("book_changes_2026-10-*.parquet"))
    if len(files)!=31: raise RuntimeError(f"Expected 31 daily book files, found {len(files)}")
    frames=[]
    for p in files:
        x=pd.read_parquet(p)
        need={"sec","mid","spread_bps",f"bid_add_{BAND}bps",f"bid_reduce_{BAND}bps",
              f"ask_add_{BAND}bps",f"ask_reduce_{BAND}bps"}
        if not need.issubset(x.columns): raise RuntimeError(f"{p} missing {sorted(need-set(x.columns))}")
        frames.append(x)
    d=pd.concat(frames,ignore_index=True).sort_values("sec").drop_duplicates("sec").reset_index(drop=True)
    if len(d)!=2_678_400: raise RuntimeError(f"Expected 2,678,400 book states, got {len(d)}")
    return d

def load_flow():
    matches=sorted(FLOW_ROOT.rglob("q3_joined.parquet"))
    if len(matches)!=1: raise RuntimeError(f"Expected one q3_joined.parquet, found {len(matches)}")
    x=pd.read_parquet(matches[0])
    need={"sec","mid","spread_bps","signed_flow","total_flow","bid_depth_10","ask_depth_10"}
    if not need.issubset(x.columns): raise RuntimeError(f"Flow panel missing {sorted(need-set(x.columns))}")
    x=x[list(need)].copy()
    x["sec"]=x.sec.astype("int64")
    return x.sort_values("sec").drop_duplicates("sec")

def bootstrap_daily(daily,rng):
    """Date-cluster percentile CI plus null-centred cluster-bootstrap p-value."""
    v=np.asarray(daily,float)
    v=v[np.isfinite(v)]
    if len(v)<5: return np.nan,np.nan,np.nan
    n=len(v); sims=np.empty(BOOT); null=np.empty(BOOT)
    centered=v-v.mean()
    for b in range(BOOT):
        ix=rng.integers(0,n,n)
        sims[b]=v[ix].mean()
        null[b]=centered[ix].mean()
    lo,hi=np.quantile(sims,[.025,.975])
    p=(1+np.sum(np.abs(null)>=abs(v.mean())))/(BOOT+1)
    return float(lo),float(hi),float(p)

def bh(p):
    p=np.asarray(p,float); out=np.full(len(p),np.nan); ok=np.isfinite(p)
    vals=p[ok]
    if not len(vals): return out
    order=np.argsort(vals); ranked=vals[order]; n=len(vals)
    q=np.minimum.accumulate((ranked*n/np.arange(1,n+1))[::-1])[::-1]
    tmp=np.empty(n); tmp[order]=np.minimum(q,1.0); out[ok]=tmp
    return out

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    book=load_book(); flow=load_flow()
    d=book.merge(flow,on="sec",how="inner",suffixes=("_book","_flow"),validate="one_to_one")
    if len(d)<2_500_000: raise RuntimeError(f"Unexpected overlap {len(d)}")
    d["mid"]=d.mid_book; d["spread_bps"]=d.spread_bps_book
    d["dt"]=pd.to_datetime(d.sec,unit="s",utc=True)
    d["date"]=d.dt.dt.strftime("%Y-%m-%d")
    d["bucket30"]=(d.sec//1800).astype("int64")
    d["buy_flow"]=((d.total_flow+d.signed_flow)/2).clip(lower=0)
    d["sell_flow"]=((d.total_flow-d.signed_flow)/2).clip(lower=0)
    idx=d.set_index("dt")
    for col in ("buy_flow","sell_flow"):
        d[f"{col}_q90"]=idx[col].rolling("1h",closed="left",min_periods=1800).quantile(.90).to_numpy()
    d["exact_prev"]=(d.sec.diff()==1)
    d["buy_pressure"]=d.buy_flow.gt(d.buy_flow_q90)&d.exact_prev
    d["sell_pressure"]=d.sell_flow.gt(d.sell_flow_q90)&d.exact_prev

    # Mutually exclusive book states for each side and second.
    specs=[]
    for pressure,side,direction in (("buy_pressure","ask","long"),("sell_pressure","bid","short")):
        add=d[f"{side}_add_{BAND}bps"].gt(0)
        reduce=d[f"{side}_reduce_{BAND}bps"].gt(0)
        states={"add_only":add&~reduce,"reduce_only":reduce&~add,"mixed":add&reduce}
        for state,mask in states.items():
            name=f"{pressure}_{side}_{state}"
            d[name]=d[pressure]&mask
            specs.append((name,pressure,side,state,direction))

    # All event timestamps excluded from every control pool.
    raw=[]
    for name,pressure,side,state,direction in specs:
        ix=np.flatnonzero(d[name].to_numpy(bool)); last=-10**18
        for i in ix:
            sec=int(d.sec.iloc[i])
            if sec-last<60: continue
            row=d.iloc[i]
            if not np.isfinite(row.mid) or row.mid<=0: continue
            addv=float(row[f"{side}_add_{BAND}bps"]); redv=float(row[f"{side}_reduce_{BAND}bps"])
            raw.append({"event_type":name,"pressure":pressure,"book_side":side,"state":state,
              "direction":direction,"i":int(i),"sec":sec,"date":row.date,
              "bucket30":int(row.bucket30),
              "split":"development_oct01_20" if sec<SPLIT_SEC else "later_oct21_31_previously_inspected",
              "flow":float(row.buy_flow if direction=="long" else row.sell_flow),
              "add_native":addv,"reduce_native":redv,
              "spread":float(row.spread_bps),
              "depth":float(row.ask_depth_10 if direction=="long" else row.bid_depth_10),
              "mid":float(row.mid)})
            last=sec
    events=pd.DataFrame(raw)
    if events.empty: raise RuntimeError("No events generated")
    sec=d.sec.to_numpy(np.int64); mid=d.mid.to_numpy(float)
    d["ret5m"]=d.mid.pct_change(300)*10000
    d["abs_ret5m"]=d.ret5m.abs()
    d["vol5m"]=d.mid.pct_change().rolling(300,min_periods=240).std()*10000
    feature_base=["spread_bps","vol5m","bid_depth_10","ask_depth_10"]
    d[feature_base]=d[feature_base].replace([np.inf,-np.inf],np.nan)
    event_secs=set(events.sec.astype(int))
    pools={(date,int(bucket)):g for (date,bucket),g in d.groupby(["date","bucket30"],sort=False)}
    all_out=[]
    rng=np.random.default_rng(SEED)
    for match_mode,retcol in (("signed_return","ret5m"),("absolute_return","abs_ret5m")):
        features=feature_base+[retcol]
        used_controls=set()
        for e in events.itertuples(index=False):
            i=int(e.i); sign=1 if e.direction=="long" else -1
            g=pools.get((e.date,e.bucket30))
            if g is None: continue
            pcol=e.pressure
            g=g.loc[~g.sec.isin(event_secs)&~g.sec.isin(used_controls)&~g[pcol]]
            if g.empty: continue
            base=d.iloc[i][features].to_numpy(float)
            candframe=g.dropna(subset=features)
            if candframe.empty or not np.isfinite(base).all(): continue
            cand=candframe[features].to_numpy(float)
            med=np.nanmedian(cand,axis=0)
            scales=np.nanmedian(np.abs(cand-med),axis=0)*1.4826
            scales=np.where(np.isfinite(scales)&(scales>1e-9),scales,1.0)
            dist=np.sqrt(np.sum(((cand-base)/scales)**2,axis=1))
            chosen=None
            for j in np.argsort(dist)[:min(30,len(dist))]:
                csec=int(candframe.sec.iloc[j]); ci=int(np.searchsorted(sec,csec))
                if ci>=len(sec) or sec[ci]!=csec or abs(csec-e.sec)<60: continue
                chosen=(ci,csec); break
            if chosen is None: continue
            ci,csec=chosen; used_controls.add(csec)
            for h in HORIZONS:
                ei=i+1+h; ce=ci+1+h
                if ei>=len(d) or ce>=len(d): continue
                if sec[ei]-e.sec!=h+1 or sec[ce]-csec!=h+1: continue
                if not np.isfinite(mid[ei]) or not np.isfinite(mid[ce]): continue
                er=sign*np.log(mid[ei]/e.mid)*10000
                cr=sign*np.log(mid[ce]/mid[ci])*10000
                all_out.append({"match_mode":match_mode,"event_type":e.event_type,
                  "direction":e.direction,"state":e.state,"split":e.split,"date":e.date,
                  "event_sec":e.sec,"control_sec":csec,"horizon_sec":h,
                  "event_bps":er,"control_bps":cr,"difference_bps":er-cr})
    od=pd.DataFrame(all_out)
    if od.empty: raise RuntimeError("No matched outcomes")
    summaries=[]
    for keys,g in od.groupby(["match_mode","event_type","direction","state","split","horizon_sec"]):
        daily=g.groupby("date").difference_bps.mean()
        lo,hi,p=bootstrap_daily(daily.to_numpy(),rng)
        evwin=(g.event_bps>0).mean()*100
        cowin=(g.control_bps>0).mean()*100
        summaries.append(dict(zip(["match_mode","event_type","direction","state","split","horizon_sec"],keys),
          matched_pairs=len(g),active_dates=g.date.nunique(),
          mean_event_bps=g.event_bps.mean(),mean_control_bps=g.control_bps.mean(),
          mean_difference_bps=g.difference_bps.mean(),daily_cluster_mean_bps=daily.mean(),
          ci95_low=lo,ci95_high=hi,bootstrap_p_null_centered=p,
          event_win_rate_pct=evwin,control_win_rate_pct=cowin,
          win_rate_difference_pp=evwin-cowin))
    sm=pd.DataFrame(summaries); sm["bh_q"]=bh(sm.bootstrap_p_null_centered)
    events.drop(columns=["i"]).to_csv(OUT/"events.csv.gz",index=False,compression="gzip")
    od.to_csv(OUT/"matched_outcomes.csv.gz",index=False,compression="gzip")
    sm.to_csv(OUT/"matched_summary.csv",index=False)
    # Audit overlap across mutually exclusive states for each pressure/side.
    overlap=[]
    for pressure,side,_ in (("buy_pressure","ask","long"),("sell_pressure","bid","short")):
        for a,b in (("add_only","reduce_only"),("add_only","mixed"),("reduce_only","mixed")):
            sa=set(events.loc[(events.pressure==pressure)&(events.state==a),"sec"])
            sb=set(events.loc[(events.pressure==pressure)&(events.state==b),"sec"])
            overlap.append({"pressure":pressure,"side":side,"state_a":a,"state_b":b,
                            "shared_seconds":len(sa&sb)})
    coverage={"book_seconds":len(book),"flow_seconds":len(flow),"joined_seconds":len(d),
      "join_coverage_vs_book_pct":len(d)/len(book)*100,
      "first_utc":d.dt.min().isoformat(),"last_utc":d.dt.max().isoformat(),
      "active_dates":int(d.date.nunique()),"event_rows":len(events),
      "unique_event_seconds":int(events.sec.nunique()),"matched_outcome_rows":len(od),
      "event_counts":[{"event_type":str(k[0]),"split":str(k[1]),"events":int(v)}
        for k,v in events.groupby(["event_type","split"]).size().items()],
      "state_overlap_audit":overlap,
      "classification":"mutually exclusive add_only/reduce_only/mixed per side and second",
      "matching_sensitivity":["signed trailing 5m return","absolute trailing 5m return"],
      "bootstrap":"date-level cluster bootstrap CI and null-centred cluster bootstrap p; BH across all summary rows",
      "limitations":"10bps cumulative side-band changes only; no exact price-level trade matching, cancellation attribution, order identity, queue or executable fills",
      "split_note":"Oct21-31 previously inspected, not pristine holdout"}
    (OUT/"coverage.json").write_text(json.dumps(coverage,indent=2,default=str))
    print(json.dumps({"coverage":coverage,"summary":sm.to_dict(orient="records")},indent=2,default=str),flush=True)

if __name__=="__main__": main()
