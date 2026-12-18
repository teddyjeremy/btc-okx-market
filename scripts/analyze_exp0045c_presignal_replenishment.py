#!/usr/bin/env python3
"""EXP-0045C pre-signal same-price depth-restoration diagnostic.

Inputs: three targeted L2-shard ZIPs, the source-0 trade matcher ZIP, and the
frozen matched-control manifest ZIP. This is a displayed-book diagnostic,
not a cancellation-rate or participant-attribution estimator.
"""
from __future__ import annotations
import argparse, io, os, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from numba import njit

@njit
def process_groups(ts, old, new, red, add, mid_after, price, sidecode,
                   eligible, starts, ends):
    out_i=[]; out_r1=[]; out_r5=[]; out_n1=[]; out_n5=[]
    out_l1=[]; out_l5=[]; out_a1=[]; out_a5=[]
    for g in range(len(starts)):
        s=starts[g]; e=ends[g]; i=s
        while i<e:
            if not eligible[i]:
                i += 1
                continue
            base=old[i]; t=ts[i]
            restored1=False; restored5=False; near1=False; near5=False
            lat1=-1; lat5=-1; adds1=0.0; adds5=0.0
            j=i+1
            while j<e and ts[j] <= t+5000:
                if ts[j] > t:
                    adds5 += add[j]
                    if ts[j] <= t+1000:
                        adds1 += add[j]
                    if new[j] >= base:
                        restored5=True; lat5=ts[j]-t
                        dist=(price[i]-mid_after[j])/mid_after[j]*10000.0 if sidecode[i]==1 else (mid_after[j]-price[i])/mid_after[j]*10000.0
                        near5=(dist>=-1e-6 and dist<=1.0)
                        if ts[j] <= t+1000:
                            restored1=True; lat1=ts[j]-t; near1=near5
                        break
                j += 1
            out_i.append(i); out_r1.append(restored1); out_r5.append(restored5)
            out_n1.append(near1); out_n5.append(near5)
            out_l1.append(lat1); out_l5.append(lat5); out_a1.append(adds1); out_a5.append(adds5)
            i = j+1 if j<e and restored5 else max(j, i+1)
    return out_i,out_r1,out_r5,out_n1,out_n5,out_l1,out_l5,out_a1,out_a5

def bh_adjust(p_values):
    p=np.asarray(p_values,dtype=float); n=len(p)
    order=np.argsort(p); q=np.empty(n,dtype=float); running=1.0
    for j in range(n-1,-1,-1):
        i=order[j]; running=min(running,p[i]*n/(j+1)); q[i]=running
    return q

def cluster_inference(frame, metric, draws=20000, seed=20261218):
    rng=np.random.default_rng(seed)
    vals=frame.groupby("utc_date")[metric].mean().dropna().to_numpy(float)
    n=len(vals)
    if n<2: return np.nan,np.nan,np.nan,np.nan,n
    obs=float(vals.mean()); boot=np.empty(draws)
    for b in range(draws): boot[b]=vals[rng.integers(0,n,n)].mean()
    lo,hi=np.quantile(boot,[.025,.975])
    signs=rng.choice(np.array([-1.0,1.0]),size=(draws,n))
    null=(signs*vals).mean(axis=1)
    p=(1+np.count_nonzero(np.abs(null)>=abs(obs)))/(draws+1)
    return obs,float(lo),float(hi),float(p),n

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--l2-shards",nargs="+",required=True)
    ap.add_argument("--trade-artifact",required=True)
    ap.add_argument("--manifest-artifact",required=True)
    ap.add_argument("--out-dir",required=True)
    ap.add_argument("--bootstrap-draws",type=int,default=20000)
    a=ap.parse_args(); outdir=Path(a.out_dir); outdir.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(a.manifest_artifact) as z:
        pairs=pd.read_csv(io.BytesIO(z.read("matches_primary_30m.csv")))
        samples=pd.read_csv(io.BytesIO(z.read("matched_samples_primary_30m.csv")))
    with zipfile.ZipFile(a.trade_artifact) as z:
        trades=pd.read_csv(io.BytesIO(z.read("source0_window_trades.csv.gz")),compression="gzip")
    trades["price_key"]=trades.price.round(8)
    trade_map=(trades.groupby(["sample_id","ts_ms","side","price_key"],sort=False).qty.sum()
               .reset_index().rename(columns={"qty":"exact_ms_trade_qty","price_key":"price"}))
    all_episodes=[]
    for shard in a.l2_shards:
        with zipfile.ZipFile(shard) as z:
            members=[n for n in z.namelist() if n.endswith("/window_updates.csv.gz")]
            for member in members:
                df=pd.read_csv(io.BytesIO(z.read(member)),compression="gzip")
                if df.empty: continue
                # Keep all price-level updates from -30s through signal close.
                # Only depletion starts are restricted to 0-1bp and -30s..-5s.
                df=df[(df.ts_ms >= (df.event_sec-30)*1000)&(df.ts_ms <= df.event_sec*1000)].copy()
                if df.empty: continue
                dist=np.where(df.side.eq("ask"),(df.price-df.mid_before)/df.mid_before*10000,
                              (df.mid_before-df.price)/df.mid_before*10000)
                df["eligible_start"]=(df.reduce_qty.gt(0)&df.old_qty.gt(0)&
                    (df.ts_ms >= (df.event_sec-30)*1000)&(df.ts_ms <= (df.event_sec-5)*1000)&
                    (dist>=-1e-6)&(dist<=1.0))
                df["price_key"]=df.price.round(8)
                df=df.sort_values(["sample_id","side","price_key","ts_ms","event_seq"],kind="mergesort").reset_index(drop=True)
                changed=(df.sample_id.ne(df.sample_id.shift())|df.side.ne(df.side.shift())|
                         df.price_key.ne(df.price_key.shift())).to_numpy()
                starts=np.flatnonzero(changed); ends=np.r_[starts[1:],len(df)]
                sidecode=np.where(df.side.eq("ask"),1,0).astype(np.int64)
                idx,r1,r5,n1,n5,l1,l5,a1,a5=process_groups(
                    df.ts_ms.to_numpy(np.int64),df.old_qty.to_numpy(float),df.new_qty.to_numpy(float),
                    df.reduce_qty.to_numpy(float),df.add_qty.to_numpy(float),df.mid_after.to_numpy(float),
                    df.price.to_numpy(float),sidecode,df.eligible_start.to_numpy(bool),
                    starts.astype(np.int64),ends.astype(np.int64))
                if not idx: continue
                ep=df.iloc[idx][["sample_id","role","family","direction","event_sec","side","price_key",
                                 "ts_ms","old_qty","new_qty","reduce_qty"]].copy()
                ep=ep.rename(columns={"price_key":"price","old_qty":"pre_qty","new_qty":"post_qty"})
                ep["restored_1s"]=r1; ep["restored_5s"]=r5
                ep["near_touch_restored_1s"]=n1; ep["near_touch_restored_5s"]=n5
                ep["restore_latency_1s_ms"]=l1; ep["restore_latency_5s_ms"]=l5
                ep["adds_1s"]=a1; ep["adds_5s"]=a5
                all_episodes.append(ep)
        print(f"Processed {os.path.basename(shard)}; cumulative episodes={sum(map(len,all_episodes)):,}")
    episodes=pd.concat(all_episodes,ignore_index=True)
    episodes=episodes.merge(trade_map,on=["sample_id","ts_ms","side","price"],how="left")
    episodes["exact_ms_trade_qty"]=episodes.exact_ms_trade_qty.fillna(0.0)
    episodes["exact_ms_trade_linked"]=episodes.exact_ms_trade_qty.gt(0)
    episodes=episodes.merge(samples[["sample_id","match_id"]],on="sample_id",how="left")
    episodes.to_csv(outdir/"presignal_replenishment_episodes.csv.gz",index=False,compression="gzip")
    sample_side=episodes.groupby(["sample_id","role","family","direction","match_id","side"]).agg(
        episodes=("ts_ms","size"),restore1=("restored_1s","mean"),restore5=("restored_5s","mean"),
        near1=("near_touch_restored_1s","mean"),near5=("near_touch_restored_5s","mean"),
        exact_trade_linked=("exact_ms_trade_linked","sum")).reset_index()
    pair_rows=[]
    for _,pair in pairs.iterrows():
        for side in ("ask","bid"):
            ev=sample_side[(sample_side.sample_id==pair.matched_event_id)&(sample_side.side==side)].iloc[0]
            co=sample_side[(sample_side.sample_id==pair.matched_control_id)&(sample_side.side==side)].iloc[0]
            row={"match_id":pair.match_id,"event_family":pair.event_family,"utc_date":pair.utc_date,"side":side,
                 "event_episodes":int(ev.episodes),"control_episodes":int(co.episodes)}
            for metric in ("restore1","restore5","near1","near5"):
                row[f"event_{metric}"]=float(ev[metric]); row[f"control_{metric}"]=float(co[metric])
                row[f"diff_{metric}"]=float(ev[metric]-co[metric])
            row["event_exact_trade_linked"]=int(ev.exact_trade_linked)
            row["control_exact_trade_linked"]=int(co.exact_trade_linked)
            pair_rows.append(row)
    side_pairs=pd.DataFrame(pair_rows)
    side_pairs.to_csv(outdir/"presignal_replenishment_side_pairs.csv",index=False)
    tests=[]
    for family in side_pairs.event_family.unique():
        for side in ("ask","bid"):
            x=side_pairs[(side_pairs.event_family==family)&(side_pairs.side==side)]
            for metric in ("diff_restore1","diff_restore5","diff_near1","diff_near5"):
                obs,lo,hi,p,n=cluster_inference(x,metric,a.bootstrap_draws)
                tests.append({"family":family,"side":side,"metric":metric,"mean_pair_diff":obs,
                    "ci95_low":lo,"ci95_high":hi,"cluster_signflip_p":p,"date_clusters":n})
    tests=pd.DataFrame(tests); tests["BH_q_16"]=bh_adjust(tests.cluster_signflip_p.to_numpy())
    tests.to_csv(outdir/"presignal_replenishment_tests.csv",index=False)
    rates=[]
    for family in ("12bar_high_rejection","12bar_low_rejection"):
        for side in ("ask","bid"):
            for role,ff in (("event",family),("control","control_for_"+family)):
                x=sample_side[(sample_side.family==ff)&(sample_side.role==role)&(sample_side.side==side)]
                rates.append({"event_family":family,"side":side,"role":role,"samples":len(x),
                    "episodes":int(x.episodes.sum()),"same_price_restore_1s":x.restore1.mean(),
                    "same_price_restore_5s":x.restore5.mean(),"near_touch_restore_1s":x.near1.mean(),
                    "near_touch_restore_5s":x.near5.mean(),
                    "exact_ms_trade_linked_episodes":int(x.exact_trade_linked.sum())})
    pd.DataFrame(rates).to_csv(outdir/"presignal_replenishment_rates.csv",index=False)
    print(f"Total episodes={len(episodes):,}; samples={episodes.sample_id.nunique()}; pairs={len(pairs)}")
    print(tests.to_string(index=False))

if __name__=="__main__":
    main()
