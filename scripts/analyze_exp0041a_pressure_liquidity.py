#!/usr/bin/env python3
"""EXP-0041A: one-second aggressive pressure x aggregated L2 response.

This is deliberately a coarse first-stage test. EXP-0040 stores second-level
quantity changes by side and cumulative distance band, not price-level deltas.
Therefore this script does NOT claim exact trade-to-order matching, cancellations,
icebergs, or order migration. It tests whether side-level additions/reductions
condition the response to aggressive flow, then compares against date/time-matched
low-pressure controls. Only October 2026 artifacts are downloaded.
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd

BOOK_DIR = Path("book-artifact")
FLOW_ROOT = Path("flow-artifact")
OUT = Path("research-output/exp0041a")
BAND = 10
HORIZONS = (5, 15, 30, 60, 300)
SPLIT_MS = int(pd.Timestamp("2026-10-21", tz="UTC").timestamp())
BOOT = 2000
SEED = 41041

def load_book():
    files = sorted(BOOK_DIR.rglob("book_changes_2026-10-*.parquet"))
    if len(files) != 31:
        raise RuntimeError(f"Expected 31 daily EXP-0040 book files, found {len(files)}")
    frames=[]
    for p in files:
        x=pd.read_parquet(p)
        need={"sec","mid","spread_bps",f"bid_add_{BAND}bps",f"bid_reduce_{BAND}bps",
              f"ask_add_{BAND}bps",f"ask_reduce_{BAND}bps"}
        if not need.issubset(x.columns):
            raise RuntimeError(f"{p} missing columns: {sorted(need-set(x.columns))}")
        frames.append(x)
    d=pd.concat(frames,ignore_index=True).sort_values("sec").drop_duplicates("sec").reset_index(drop=True)
    if len(d)!=2_678_400:
        raise RuntimeError(f"Expected 2,678,400 reconstructed second states, got {len(d)}")
    return d

def load_flow():
    # Q3 artifact preserves the original research-output directory tree.
    # Discover the joined panel rather than assuming it is at the ZIP root.
    matches=sorted(FLOW_ROOT.rglob("q3_joined.parquet"))
    if len(matches)!=1:
        found=[str(p.relative_to(FLOW_ROOT)) for p in FLOW_ROOT.rglob("*.parquet")]
        raise FileNotFoundError(
            f"Expected exactly one q3_joined.parquet under {FLOW_ROOT}; "
            f"found {len(matches)}. Parquet files present: {found[:40]}"
        )
    flow_file=matches[0]
    print(f"Using second-level flow panel: {flow_file}",flush=True)
    x=pd.read_parquet(flow_file)
    required={"sec","mid","spread_bps","signed_flow","total_flow","bid_depth_10","ask_depth_10"}
    if not required.issubset(x.columns):
        raise RuntimeError(f"Flow panel missing columns: {sorted(required-set(x.columns))}")
    x=x[list(required)].copy()
    x["sec"]=x.sec.astype("int64")
    x=x.sort_values("sec").drop_duplicates("sec")
    return x

def add_boot_ci(values, dates, rng):
    v=np.asarray(values,float); ds=np.asarray(dates)
    good=np.isfinite(v)
    v=v[good]; ds=ds[good]
    unique=np.unique(ds)
    if len(v)<20 or len(unique)<5: return [np.nan,np.nan]
    by={d:v[ds==d] for d in unique}
    sims=np.empty(BOOT)
    for b in range(BOOT):
        sampled=rng.choice(unique,size=len(unique),replace=True)
        sims[b]=np.concatenate([by[d] for d in sampled]).mean()
    return np.quantile(sims,[.025,.975]).tolist()

def bh(p):
    p=np.asarray(p,float); out=np.full(len(p),np.nan)
    ok=np.isfinite(p); vals=p[ok]
    if not len(vals): return out
    order=np.argsort(vals); ranked=vals[order]; n=len(vals)
    q=ranked*n/np.arange(1,n+1)
    q=np.minimum.accumulate(q[::-1])[::-1]
    z=np.empty(n); z[order]=np.minimum(q,1.0); out[ok]=z
    return out

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    book=load_book()
    flow=load_flow()
    d=book.merge(flow,on="sec",how="inner",suffixes=("_book","_flow"),validate="one_to_one")
    if len(d)<2_500_000: raise RuntimeError(f"Unexpected low book/flow overlap: {len(d)}")
    d["mid"]=d.mid_book
    d["spread_bps"]=d.spread_bps_book
    d["dt"]=pd.to_datetime(d.sec,unit="s",utc=True)
    d["date"]=d.dt.dt.strftime("%Y-%m-%d")
    d["bucket30"]=(d.sec//1800).astype("int64")
    # Flow convention inherited from Q3: signed_flow positive = buyer initiated.
    d["buy_flow"]=((d.total_flow+d.signed_flow)/2).clip(lower=0)
    d["sell_flow"]=((d.total_flow-d.signed_flow)/2).clip(lower=0)
    idx=d.set_index("dt")
    for col in ("buy_flow","sell_flow"):
        d[f"{col}_q90"]=idx[col].rolling("1h",closed="left",min_periods=1800).quantile(.90).to_numpy()
        d[f"{col}_q25"]=idx[col].rolling("1h",closed="left",min_periods=1800).quantile(.25).to_numpy()
    d["exact_prev"]=(d.sec.diff()==1)
    # Direction of pressure: buy aggressors hit ask; sell aggressors hit bid.
    d["buy_pressure"]=d.buy_flow.gt(d.buy_flow_q90)&d.exact_prev
    d["sell_pressure"]=d.sell_flow.gt(d.sell_flow_q90)&d.exact_prev
    # Book add/reduce totals are within cumulative 10bps of pre-update midpoint.
    specs=[
      ("buy_pressure_ask_reduce","buy_pressure","ask","reduce","long","consumption_proxy"),
      ("buy_pressure_ask_add","buy_pressure","ask","add","long","replenishment_proxy"),
      ("sell_pressure_bid_reduce","sell_pressure","bid","reduce","short","consumption_proxy"),
      ("sell_pressure_bid_add","sell_pressure","bid","add","short","replenishment_proxy"),
    ]
    for name,p,side,kind,direction,mechanism in specs:
        d[name]=d[p]&d[f"{side}_{kind}_{BAND}bps"].gt(0)
    # Require minimum separation to avoid overlapping event clusters.
    raw=[]
    for name,p,side,kind,direction,mechanism in specs:
        flag=d[name].to_numpy(bool)
        ix=np.flatnonzero(flag); last=-10**18
        for i in ix:
            sec=int(d.sec.iloc[i])
            if sec-last<60: continue
            row=d.iloc[i]
            if not np.isfinite(row.mid) or row.mid<=0: continue
            raw.append({"event_type":name,"direction":direction,"mechanism":mechanism,
                        "book_side":side,"change_type":kind,
                        "i":i,"sec":sec,"date":row.date,"bucket30":int(row.bucket30),
                        "split":"development_oct01_20" if sec*1000<SPLIT_MS else "later_oct21_31_previously_inspected",
                        "flow":float(row.buy_flow if direction=="long" else row.sell_flow),
                        "book_change_native":float(row[f"{side}_{kind}_{BAND}bps"]),
                        "spread":float(row.spread_bps),
                        "depth":float(row.ask_depth_10 if direction=="long" else row.bid_depth_10),
                        "mid":float(row.mid)})
            last=sec
    events=pd.DataFrame(raw)
    # Feature path for matched controls: same date + 30m bucket, low pressure,
    # nearest on spread, trailing 5m absolute return, trailing 5m volatility,
    # and opposing-side depth. No event timestamp is eligible as a control.
    sec=d.sec.to_numpy(np.int64); mid=d.mid.to_numpy(float)
    d["ret5m"]=d.mid.pct_change(300)*10000
    d["vol5m"]=d.mid.pct_change().rolling(300,min_periods=240).std()*10000
    feature_cols=["spread_bps","ret5m","vol5m","bid_depth_10","ask_depth_10"]
    d[feature_cols]=d[feature_cols].replace([np.inf,-np.inf],np.nan)
    event_secs=set(events.sec.astype(int)) if len(events) else set()
    used_control_secs=set()
    control_pool={}
    for (date,bucket),g in d.groupby(["date","bucket30"],sort=False):
        control_pool[(date,int(bucket))]=g
    rng=np.random.default_rng(SEED)
    outcomes=[]
    for e in events.itertuples(index=False):
        i=int(e.i); sign=1 if e.direction=="long" else -1
        # matched control candidates are same UTC date and 30m bucket, low flow,
        # exclude every event second, and must have complete forward path.
        g=control_pool.get((e.date,e.bucket30))
        if g is None: continue
        pressure_col="buy_pressure" if e.direction=="long" else "sell_pressure"
        g=g.loc[~g.sec.isin(event_secs)&~g.sec.isin(used_control_secs)&~g[pressure_col]]
        if len(g)==0: continue
        base=d.iloc[i][feature_cols].to_numpy(float)
        if not np.isfinite(base).all(): continue
        candidates=g.dropna(subset=feature_cols).copy()
        if len(candidates)==0: continue
        cand=candidates[feature_cols].to_numpy(float)
        scales=np.nanmedian(np.abs(cand-np.nanmedian(cand,axis=0)),axis=0)*1.4826
        scales=np.where(np.isfinite(scales)&(scales>1e-9),scales,1.0)
        dist=np.sqrt(np.nansum(((cand-base)/scales)**2,axis=1))
        order=np.argsort(dist)
        chosen=None
        for j in order[:min(30,len(order))]:
            csec=int(candidates.sec.iloc[j]); ci=int(np.searchsorted(sec,csec))
            if ci>=len(sec) or sec[ci]!=csec: continue
            if abs(csec-e.sec)<60: continue
            chosen=(ci,csec); break
        if chosen is None: continue
        ci,csec=chosen
        used_control_secs.add(csec)
        for h in HORIZONS:
            ei=i+1+h; ce=ci+1+h
            if ei>=len(d) or ce>=len(d): continue
            if sec[ei]-e.sec!=h+1 or sec[ce]-csec!=h+1: continue
            if not np.isfinite(mid[ei]) or not np.isfinite(mid[ce]): continue
            er=sign*np.log(mid[ei]/e.mid)*10000
            cr=sign*np.log(mid[ce]/mid[ci])*10000
            outcomes.append({"event_type":e.event_type,"direction":e.direction,"mechanism":e.mechanism,
              "split":e.split,"date":e.date,"event_sec":e.sec,"control_sec":csec,
              "horizon_sec":h,"event_mid_response_bps":er,"control_mid_response_bps":cr,
              "matched_difference_bps":er-cr,"event_flow_native":e.flow,
              "event_book_change_native":e.book_change_native})
    od=pd.DataFrame(outcomes)
    events.drop(columns=["i"],errors="ignore").to_csv(OUT/"events.csv.gz",index=False,compression="gzip")
    od.to_csv(OUT/"matched_outcomes.csv.gz",index=False,compression="gzip")
    summaries=[]
    if len(od):
        for keys,g in od.groupby(["event_type","direction","mechanism","split","horizon_sec"]):
            vals=g.matched_difference_bps.to_numpy(float)
            ci=add_boot_ci(vals,g.date.to_numpy(),rng)
            summaries.append(dict(zip(["event_type","direction","mechanism","split","horizon_sec"],keys),
                matched_pairs=len(g),active_dates=g.date.nunique(),mean_event_bps=g.event_mid_response_bps.mean(),
                mean_control_bps=g.control_mid_response_bps.mean(),mean_difference_bps=np.mean(vals),
                median_difference_bps=np.median(vals),ci95_low=ci[0],ci95_high=ci[1],
                win_rate_difference_pct=(vals>0).mean()*100))
    sm=pd.DataFrame(summaries)
    if len(sm):
        # Cluster bootstrap p-value for difference from zero using date resampling.
        ps=[]
        for r in sm.itertuples(index=False):
            g=od[(od.event_type==r.event_type)&(od.split==r.split)&(od.horizon_sec==r.horizon_sec)]
            vals=g.matched_difference_bps.to_numpy(float); dates=g.date.to_numpy()
            unique=np.unique(dates); by={dt:vals[dates==dt] for dt in unique}
            sims=np.empty(BOOT)
            for b in range(BOOT):
                samp=rng.choice(unique,size=len(unique),replace=True)
                sims[b]=np.concatenate([by[x] for x in samp]).mean()
            ps.append(min(1.0,2*min((sims<=0).mean(),(sims>=0).mean())))
        sm["bootstrap_p"]=ps
        sm["bh_q"]=bh(sm.bootstrap_p)
    sm.to_csv(OUT/"matched_summary.csv",index=False)
    # Basic daily coverage and descriptive accounting.
    coverage={"book_seconds":len(book),"flow_seconds":len(flow),"joined_seconds":len(d),
              "join_coverage_vs_book_pct":len(d)/len(book)*100,
              "first_utc":d.dt.min().isoformat(),"last_utc":d.dt.max().isoformat(),
              "active_dates":int(d.date.nunique()),"events":len(events),"matched_outcome_rows":len(od),
              "event_counts":[{"event_type":str(k[0]),"split":str(k[1]),"events":int(v)} for k,v in events.groupby(["event_type","split"]).size().items()] if len(events) else [],
              "method_limit":"10bps cumulative band-level changes only; no exact price-level trade matching or individual order identity",
              "control_method":"nearest standardized pre-event spread, trailing 5m return, trailing 5m volatility and bid/ask depth among low-pressure seconds in same UTC date and 30m bucket; all event seconds excluded",
              "bootstrap":"date-cluster bootstrap; 2000 replicates; BH correction across event family x split x horizon rows",
              "split_note":"Oct21-31 was previously inspected; not pristine holdout"}
    (OUT/"coverage.json").write_text(json.dumps(coverage,indent=2,default=str))
    print(json.dumps({"coverage":coverage,"summary":sm.to_dict(orient="records")},indent=2,default=str),flush=True)

if __name__=="__main__": main()
