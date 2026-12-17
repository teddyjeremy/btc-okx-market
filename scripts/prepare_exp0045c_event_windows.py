#!/usr/bin/env python3
"""EXP-0045C targeted L2 extraction: retain only event/control windows.

The full book is reconstructed in exchange event order, but output is restricted
to windows around supplied event/control timestamps. Snapshot messages reset
state and are never emitted as live add/reduce events.
"""
from __future__ import annotations
import argparse, csv, gzip, json, os, tarfile
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

REPO = "ndeda/btc-okx-market-data"

def dec(v):
    return Decimal(str(v))

def fmt(v):
    return format(v.normalize(), "f") if v else "0"

def load_samples(path: Path, day_start: int, day_end: int):
    rows=[]
    with path.open(newline="", encoding="utf-8") as f:
        reader=csv.DictReader(f)
        fields=set(reader.fieldnames or [])
        ts_col=next((x for x in ("timestamp_sec","entry_sec","signal_close_sec","sec") if x in fields),None)
        if ts_col is None:
            raise ValueError("Samples CSV needs timestamp_sec, entry_sec, signal_close_sec, or sec")
        for i,r in enumerate(reader):
            ts=int(r[ts_col])
            if day_start <= ts < day_end:
                sid=r.get("sample_id") or r.get("event_id") or str(i)
                rows.append({"sample_id":sid,"timestamp_sec":ts,
                             "role":r.get("role","event"),
                             "family":r.get("family",""),
                             "direction":r.get("direction","")})
    rows.sort(key=lambda x:(x["timestamp_sec"],x["sample_id"]))
    if not rows: raise ValueError("No samples for requested UTC date")
    if len({x["sample_id"] for x in rows}) != len(rows):
        raise ValueError("sample_id/event_id values must be unique within the date")
    return rows

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--date",required=True)
    p.add_argument("--samples",required=True,help="CSV containing event/control timestamps")
    p.add_argument("--output",default="exp0045c-window-output")
    p.add_argument("--before",type=int,default=60)
    p.add_argument("--after",type=int,default=60)
    a=p.parse_args()
    day=datetime.strptime(a.date,"%Y-%m-%d").replace(tzinfo=timezone.utc)
    if day.strftime("%Y-%m")!="2026-10": raise ValueError("October 2026 only")
    if a.before<0 or a.after<0: raise ValueError("Window lengths must be non-negative")
    lo=int(day.timestamp()); hi=lo+86400
    samples=load_samples(Path(a.samples),lo,hi)
    intervals=[{**s,"start":max(lo,s["timestamp_sec"]-a.before),
                "end":min(hi-1,s["timestamp_sec"]+a.after)} for s in samples]
    rel=f"raw/okx/orderbook_5000/2026/10/BTC-USDT-SWAP-L2orderbook-5000lv-{a.date}.tar.gz"
    from huggingface_hub import hf_hub_download
    archive=hf_hub_download(repo_id=REPO,repo_type="dataset",filename=rel,
                            cache_dir="hf-cache",token=os.getenv("HF_TOKEN") or None)
    out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    asks={}; bids={}; best_a=None; best_b=None
    active={}; next_i=0; prev_ts=None; first_ts=None; last_ts=None; seq=0; snapshots=updates=ooo=0
    window_messages=window_updates=0; invalid_mid=0; baseline_rows=baseline_level_rows=0
    with gzip.open(out/"window_updates.csv.gz","wt",newline="",encoding="utf-8") as uf, \
         gzip.open(out/"window_states.csv.gz","wt",newline="",encoding="utf-8") as sf, \
         (out/"window_start_depth.csv").open("w",newline="",encoding="utf-8") as bf, \
         gzip.open(out/"window_start_levels.csv.gz","wt",newline="",encoding="utf-8") as lf:
        uw=csv.writer(uf); uw.writerow(["sample_id","role","family","direction","event_sec","event_seq","ts_ms","sec","side","price","old_qty","new_qty","add_qty","reduce_qty","mid_before","mid_after"])
        sw=csv.writer(sf); sw.writerow(["sample_id","role","event_sec","event_seq","ts_ms","sec","action","best_bid","best_ask","mid","quote_age_ms"])
        bw=csv.writer(bf); bw.writerow(["sample_id","role","family","direction","event_sec","window_start_sec","baseline_ts_ms","baseline_age_ms","side","distance_band_bps","depth_native"])
        lw=csv.writer(lf); lw.writerow(["sample_id","role","family","direction","event_sec","window_start_sec","baseline_ts_ms","baseline_age_ms","side","price","distance_bps","quantity_native"])
        def valid_mid():
            return best_a is not None and best_b is not None and best_a>best_b
        def midval():
            return (best_a+best_b)/2 if valid_mid() else None
        def depth_rows(sample, ts):
            nonlocal baseline_rows, baseline_level_rows
            m=midval()
            if m is None: return
            age=ts-last_state_ts if last_state_ts is not None else -1
            for side,book in (("ask",asks),("bid",bids)):
                sums=[Decimal(0)]*5
                for pxs,q in book.items():
                    px=dec(pxs)
                    d=abs(px/m-1)*Decimal(10000)
                    if d<1: j=0
                    elif d<2: j=1
                    elif d<5: j=2
                    elif d<10: j=3
                    else: continue
                    sums[j]+=q
                    lw.writerow([sample["sample_id"],sample["role"],sample["family"],sample["direction"],sample["timestamp_sec"],sample["start"],last_state_ts if last_state_ts is not None else -1,age,side,pxs,fmt(d),fmt(q)])
                    baseline_level_rows+=1
                for band,val in zip(("0_1","1_2","2_5","5_10"),sums):
                    bw.writerow([sample["sample_id"],sample["role"],sample["family"],sample["direction"],sample["timestamp_sec"],sample["start"],last_state_ts if last_state_ts is not None else -1,age,side,band,fmt(val)])
                    baseline_rows+=1
        last_state_ts=None
        with tarfile.open(archive,mode="r|gz") as tar:
            for member in tar:
                if not member.isfile() or not member.name.endswith(".data"): continue
                stream=tar.extractfile(member)
                if stream is None: continue
                for raw in stream:
                    if not raw.strip(): continue
                    o=json.loads(raw,parse_float=Decimal)
                    ts=int(o["ts"]); seq+=1; sec=ts//1000; action=str(o.get("action",""))
                    if not (1_700_000_000_000<=ts<2_000_000_000_000):
                        raise RuntimeError(f"Unexpected timestamp: {ts}")
                    if first_ts is None: first_ts=ts
                    if prev_ts is not None and ts<prev_ts: ooo+=1
                    while next_i<len(intervals) and intervals[next_i]["start"]<=sec:
                        s=intervals[next_i]
                        if s["end"]>=sec:
                            active[s["sample_id"]]=s
                            depth_rows(s,ts)
                        next_i+=1
                    for sid in list(active):
                        if sec>active[sid]["end"]: del active[sid]
                    before=midval()
                    if action=="snapshot":
                        asks={format(dec(x[0]).normalize(),"f"):dec(x[1]) for x in o.get("asks",[]) if dec(x[1])>0}
                        bids={format(dec(x[0]).normalize(),"f"):dec(x[1]) for x in o.get("bids",[]) if dec(x[1])>0}
                        best_a=min((dec(x) for x in asks),default=None)
                        best_b=max((dec(x) for x in bids),default=None)
                        snapshots+=1
                    elif action=="update":
                        updates+=1
                        for side,book,levels in (("ask",asks,o.get("asks",[])),("bid",bids,o.get("bids",[]))):
                            for x in levels:
                                if len(x)<2: continue
                                key=format(dec(x[0]).normalize(),"f"); old=book.get(key,Decimal(0)); new=dec(x[1])
                                add=max(Decimal(0),new-old); red=max(Decimal(0),old-new)
                                px=dec(key)
                                if new>0:
                                    book[key]=new
                                    if side=="ask" and (best_a is None or px<best_a): best_a=px
                                    if side=="bid" and (best_b is None or px>best_b): best_b=px
                                else:
                                    book.pop(key,None)
                                    if side=="ask" and best_a==px: best_a=min((dec(z) for z in asks),default=None)
                                    if side=="bid" and best_b==px: best_b=max((dec(z) for z in bids),default=None)
                                if (add or red) and active:
                                    for s in active.values():
                                        uw.writerow([s["sample_id"],s["role"],s["family"],s["direction"],s["timestamp_sec"],seq,ts,sec,side,key,fmt(old),fmt(new),fmt(add),fmt(red),fmt(before) if before else "",fmt(midval()) if midval() else ""])
                                        window_updates+=1
                    else:
                        raise RuntimeError(f"Unexpected book action: {action}")
                    if active:
                        m=midval()
                        if m is None: invalid_mid+=1
                        for s in active.values():
                            sw.writerow([s["sample_id"],s["role"],s["timestamp_sec"],seq,ts,sec,action,fmt(best_b) if best_b else "",fmt(best_a) if best_a else "",fmt(m) if m else "",ts-last_state_ts if last_state_ts is not None else -1])
                            window_messages+=1
                    last_state_ts=ts; last_ts=ts; prev_ts=ts
    if ooo: raise RuntimeError(f"Out-of-order L2 timestamps: {ooo}; discard output")
    meta={"experiment":"EXP-0045C-targeted-window-extraction","date_utc":a.date,
          "archive":rel,"samples_in_date":len(samples),
          "sample_roles":{role:sum(1 for s in samples if s["role"]==role) for role in sorted({s["role"] for s in samples})},
          "first_raw_ts_ms":first_ts,"last_raw_ts_ms":last_ts,
          "window_before_seconds":a.before,"window_after_seconds":a.after,
          "requested_windows":len(intervals),"unique_sample_timestamps":len({s["timestamp_sec"] for s in samples}),
          "window_messages":window_messages,"window_live_update_rows":window_updates,
          "baseline_depth_rows":baseline_rows,"baseline_price_level_rows":baseline_level_rows,"invalid_midpoint_window_messages":invalid_mid,
          "raw_snapshots":snapshots,"raw_updates":updates,"raw_messages":seq,
          "out_of_order_timestamps":ooo,
          "outputs":["window_updates.csv.gz","window_states.csv.gz","window_start_depth.csv","window_start_levels.csv.gz"],
          "limitations":["window outputs are repeated per sample when windows overlap",
                         "snapshot resets initialise state and are not live updates",
                         "displayed quantity changes are not cancellation or participant identity",
                         "baseline depth is the reconstructed book at the first message at/after window start",
                         "quote_age_ms is measured from the prior raw book message, not an exchange quote-age field"]}
    (out/"metadata.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps(meta,indent=2),flush=True)

if __name__=="__main__": main()
