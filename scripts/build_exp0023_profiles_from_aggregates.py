#!/usr/bin/env python3
"""Build causal rolling trade-print profiles from EXP-0023A Parquet aggregates."""
from __future__ import annotations
import json
from collections import deque
from pathlib import Path
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

AGG = Path("aggregate/minute_price_source_aggregates.parquet")
PANEL = Path("input/base_5m_panel.parquet")
OUT = Path("research-output/exp0023-profiles")
START_DAY = "2026-10-01"
WINDOWS = {"1h":60,"4h":240,"24h":1440}
SOURCES = ("0","1","all")

def apply_hist(dst, src, sign=1.0):
    for p, v in src.items():
        cur = dst.get(p)
        if cur is None:
            if sign < 0: continue
            cur = [0.0,0.0,0.0]; dst[p]=cur
        cur[0] += sign*v[0]; cur[1] += sign*v[1]; cur[2] += sign*v[2]
        if cur[0] <= 1e-9: dst.pop(p,None)

def profile(hist, close, prefix, coverage, required, valid):
    out={f"{prefix}_coverage_minutes":int(coverage),f"{prefix}_required_minutes":int(required),f"{prefix}_valid":bool(valid)}
    names=("poc_price","vah_price","val_price","poc_distance_bps","vah_distance_bps","val_distance_bps",
           "value_location","value_area_width_bps","value_area_share","poc_share","total_qty_native",
           "buy_qty_native","sell_qty_native","delta_qty_native","delta_ratio","profile_hhi","profile_skew",
           "active_price_levels","nearest_hvn_price","nearest_lvn_price","nearest_hvn_distance_bps","nearest_lvn_distance_bps")
    if not valid or not hist or not np.isfinite(close) or close<=0:
        out.update({f"{prefix}_{n}":np.nan for n in names}); return out
    prices=np.fromiter(sorted(hist),dtype=np.float64)
    vals=np.asarray([hist[p] for p in prices],dtype=np.float64)
    qty,buy,sell=vals[:,0],vals[:,1],vals[:,2]
    total=float(qty.sum())
    if total<=0:
        out.update({f"{prefix}_{n}":np.nan for n in names}); return out
    poc_i=int(np.argmax(qty)); target=total*.70; left=right=poc_i; included=float(qty[poc_i])
    while included<target and (left>0 or right<len(prices)-1):
        lv=qty[left-1] if left>0 else -1.; rv=qty[right+1] if right<len(prices)-1 else -1.
        if lv>rv: left-=1; included+=float(qty[left])
        elif rv>lv: right+=1; included+=float(qty[right])
        else:
            if left>0: left-=1; included+=float(qty[left])
            if right<len(prices)-1 and included<target: right+=1; included+=float(qty[right])
    mean=float(np.average(prices,weights=qty)); var=float(np.average((prices-mean)**2,weights=qty))
    sd=np.sqrt(max(var,0.)); skew=float(np.average(((prices-mean)/sd)**3,weights=qty)) if sd>0 else 0.
    delta=float(buy.sum()-sell.sum()); sides=float(buy.sum()+sell.sum())
    smooth=np.convolve(qty,np.array([.25,.5,.25]),mode="same") if len(qty)>=3 else qty.copy()
    q75,q25=np.quantile(smooth,[.75,.25])
    peaks=[i for i in range(1,len(qty)-1) if smooth[i]>=smooth[i-1] and smooth[i]>=smooth[i+1] and smooth[i]>=q75]
    troughs=[i for i in range(1,len(qty)-1) if smooth[i]<=smooth[i-1] and smooth[i]<=smooth[i+1] and smooth[i]<=q25]
    if not peaks: peaks=[poc_i]
    hi=min(peaks,key=lambda i:abs(prices[i]-close))
    lo=min(troughs,key=lambda i:abs(prices[i]-close)) if troughs else None
    poc=float(prices[poc_i]); vah=float(prices[right]); val=float(prices[left])
    vals_out={"poc_price":poc,"vah_price":vah,"val_price":val,
      "poc_distance_bps":(close/poc-1)*1e4,"vah_distance_bps":(close/vah-1)*1e4,
      "val_distance_bps":(close/val-1)*1e4,"value_location":(close-val)/(vah-val) if vah>val else np.nan,
      "value_area_width_bps":(vah/val-1)*1e4 if val>0 else np.nan,
      "value_area_share":included/total,"poc_share":float(qty[poc_i]/total),"total_qty_native":total,
      "buy_qty_native":float(buy.sum()),"sell_qty_native":float(sell.sum()),"delta_qty_native":delta,
      "delta_ratio":delta/sides if sides else np.nan,"profile_hhi":float(np.sum((qty/total)**2)),
      "profile_skew":skew,"active_price_levels":int(len(prices)),"nearest_hvn_price":float(prices[hi]),
      "nearest_lvn_price":float(prices[lo]) if lo is not None else np.nan,
      "nearest_hvn_distance_bps":(close/prices[hi]-1)*1e4,
      "nearest_lvn_distance_bps":(close/prices[lo]-1)*1e4 if lo is not None else np.nan}
    out.update({f"{prefix}_{k}":v for k,v in vals_out.items()}); return out

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    panel=pd.read_parquet(PANEL).sort_values("close_ms").reset_index(drop=True)
    closes=panel.close_ms.astype("int64").to_numpy()
    close_prices=panel.close.astype(float).to_numpy()
    if not len(closes): raise RuntimeError("Empty base panel")
    # Rolling histograms and queues are separate by public trade source.
    states={w:{"q":deque(),"h":{s:{} for s in SOURCES},"mins":m} for w,m in WINDOWS.items()}
    session={"date":None,"mins":0,"h":{s:{} for s in SOURCES}}
    prevday=None
    outrows=[]; ci=0; current_min=None; minute={s:{} for s in SOURCES}
    first_min=None; last_min=None; agg_rows=0; represented=0
    def reset_minute(m):
        nonlocal current_min,minute
        current_min=m; minute={s:{} for s in SOURCES}
    def finalize(m, maps):
        nonlocal session,prevday,last_min
        day=pd.to_datetime(m,unit="ms",utc=True).strftime("%Y-%m-%d")
        if session["date"] is None: session["date"]=day
        elif session["date"]!=day:
            prevday={"date":session["date"],"mins":session["mins"],"h":{s:{p:v.copy() for p,v in session["h"][s].items()} for s in SOURCES}}
            session={"date":day,"mins":0,"h":{s:{} for s in SOURCES}}
        session["mins"]+=1
        for s in SOURCES: apply_hist(session["h"][s],maps[s])
        for st in states.values():
            st["q"].append((m,maps))
            for s in SOURCES: apply_hist(st["h"][s],maps[s])
            cutoff=m+60000-st["mins"]*60000
            while st["q"] and st["q"][0][0]<cutoff:
                _,old=st["q"].popleft()
                for s in SOURCES: apply_hist(st["h"][s],old[s],-1)
        last_min=m
        end=m+60000
        while ci_holder[0]<len(closes) and int(closes[ci_holder[0]])<=end:
            idx=ci_holder[0]; c=int(closes[idx]); dayc=pd.to_datetime(c,unit="ms",utc=True).strftime("%Y-%m-%d")
            row={"close_ms":c,"close":float(close_prices[idx])}
            for w,st in states.items():
                cov=len(st["q"]); full=cov>=st["mins"] and first_min is not None and c-st["mins"]*60000>=first_min and c<=last_min+60000
                for s in SOURCES:
                    key={"0":"normal","1":"rpi","all":"all"}[s]
                    row.update(profile(st["h"][s],close_prices[idx],f"vp_{w}_{key}",cov,st["mins"],full))
            elapsed=max(0,(c-int(pd.Timestamp(dayc,tz="UTC").value//1_000_000))//60000)
            sessfull=session["date"]==dayc and session["mins"]>=elapsed and session["mins"]>0 and c<=last_min+60000
            for s in SOURCES:
                key={"0":"normal","1":"rpi","all":"all"}[s]
                row.update(profile(session["h"][s],close_prices[idx],f"vp_session_{key}",session["mins"],elapsed,sessfull))
            if prevday is not None:
                prev_date=(pd.Timestamp(dayc,tz="UTC")-pd.Timedelta(days=1)).strftime("%Y-%m-%d")
                pfull=prevday["date"]==prev_date and prevday["mins"]==1440
                for s in SOURCES:
                    key={"0":"normal","1":"rpi","all":"all"}[s]
                    row.update(profile(prevday["h"][s],close_prices[idx],f"vp_previous_day_{key}",prevday["mins"],1440,pfull))
            else:
                for s in SOURCES:
                    key={"0":"normal","1":"rpi","all":"all"}[s]
                    row.update(profile({},close_prices[idx],f"vp_previous_day_{key}",0,1440,False))
            outrows.append(row); ci_holder[0]+=1
    ci_holder=[0]
    parquet=pq.ParquetFile(AGG)
    for batch in parquet.iter_batches(batch_size=250000,columns=["minute_ms","price","source","trade_count","qty_native","buy_qty_native","sell_qty_native"]):
        a=batch.to_pydict()
        for m,p,s,n,q,b,ss in zip(a["minute_ms"],a["price"],a["source"],a["trade_count"],a["qty_native"],a["buy_qty_native"],a["sell_qty_native"]):
            agg_rows+=1; represented+=int(n); m=int(m); p=float(p); s=str(s)
            if first_min is None: first_min=m
            if current_min is None: reset_minute(m)
            if m!=current_min:
                finalize(current_min,minute)
                # Fill missing one-minute buckets so rolling coverage is time-based, not trade-minute based.
                nxt=current_min+60000
                while nxt<m:
                    finalize(nxt,{x:{} for x in SOURCES}); nxt+=60000
                reset_minute(m)
            target=minute["all"] if s in ("0","1") else None
            vals=[float(q),float(b),float(ss)]
            if target is not None:
                cur=target.get(p)
                if cur is None: target[p]=vals
                else:
                    cur[0]+=vals[0];cur[1]+=vals[1];cur[2]+=vals[2]
                cur=minute[s].get(p)
                if cur is None: minute[s][p]=vals.copy()
                else:
                    cur[0]+=vals[0];cur[1]+=vals[1];cur[2]+=vals[2]
    if current_min is not None: finalize(current_min,minute)
    if ci_holder[0]!=len(closes):
        raise RuntimeError(f"Only emitted {ci_holder[0]} of {len(closes)} panel closes; source coverage insufficient")
    feat=pd.DataFrame(outrows)
    if len(feat)!=len(panel): raise RuntimeError(f"Profile row count {len(feat)} != panel {len(panel)}")
    for w in list(WINDOWS)+["session","previous_day"]:
        for s in ("normal","rpi","all"):
            col=f"vp_{w}_{s}_poc_price"
            feat[f"vp_{w}_{s}_poc_migration_5m_bps"]=feat[col].pct_change()*10000
    merged=panel.merge(feat.drop(columns=["close"]),on="close_ms",how="left",validate="one_to_one")
    merged.to_parquet(OUT/"btc_5m_panel_with_volume_profiles.parquet",index=False)
    feat.to_csv(OUT/"volume_profile_features.csv",index=False)
    meta={"experiment":"EXP-0023B causal profiles from compact aggregates","aggregate_rows_read":agg_rows,
      "represented_trade_count":represented,"profile_rows":len(feat),"panel_rows":len(panel),
      "first_aggregate_minute_ms":first_min,"last_aggregate_minute_ms":last_min,
      "windows_minutes":WINDOWS,"sources":{"normal":"0","rpi":"1","all":"0+1"},
      "profile_timing":"Only completed minute buckets strictly before each 5m close are included; rolling windows are [t-W,t).",
      "value_area":"70% contiguous expansion from POC, larger adjacent volume first; equal adjacent quantities add both if needed.",
      "units":"native exchange quantity units; no BTC/USD conversion assumed",
      "caveats":["The final eight hours of October are absent in source data, not zero activity.",
        "Previous UTC day profile valid only when the previous day has all 1440 source minutes.",
        "Exact observed price levels; no unverified tick-size assumption.",
        "HVN/LVN are exploratory smoothed local extrema, not institution/stop/liquidation identification."]}
    (OUT/"metadata.json").write_text(json.dumps(meta,indent=2,default=str))
    print(json.dumps(meta,indent=2,default=str),flush=True)
if __name__=="__main__": main()
