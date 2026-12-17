#!/usr/bin/env python3
"""EXP-0041C stage 1: replay one UTC day of OKX L2 and persist compact deltas."""
import argparse,csv,json,os,tarfile
from decimal import Decimal
from pathlib import Path
from huggingface_hub import hf_hub_download

REPO="ndeda/btc-okx-market-data"
def pk(v): return format(Decimal(str(v)).normalize(),"f")
def main():
 p=argparse.ArgumentParser(); p.add_argument("--date",default="2026-10-07"); p.add_argument("--output",default="stage-output"); a=p.parse_args()
 from datetime import datetime,timezone,timedelta
 d=datetime.strptime(a.date,"%Y-%m-%d").replace(tzinfo=timezone.utc)
 if d.strftime("%Y-%m")!="2026-10": raise ValueError("October 2026 only")
 rel=f"raw/okx/orderbook_5000/2026/10/BTC-USDT-SWAP-L2orderbook-5000lv-{a.date}.tar.gz"
 path=hf_hub_download(repo_id=REPO,repo_type="dataset",filename=rel,cache_dir="hf-cache",token=os.getenv("HF_TOKEN") or None)
 out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
 asks={}; bids={}; best_a=None; best_b=None; records=snaps=updates=ooo=0; snapshot_delta_rows=update_delta_rows=0; prev=None; actions={}
 delta_path=out/"book_deltas.csv.gz"; mid_path=out/"book_midpoints.csv"; event_path=out/"book_event_states.csv.gz"; mid_by_sec={}
 import gzip
 with gzip.open(delta_path,"wt",newline="",encoding="utf-8") as gz, gzip.open(event_path,"wt",newline="",encoding="utf-8") as egz:
  w=csv.writer(gz); w.writerow(["event_seq","ts_ms","sec","side","price","add_qty","reduce_qty","event_type"])
  ew=csv.writer(egz); ew.writerow(["event_seq","ts_ms","sec","event_type","best_bid","best_ask","mid"])
  with tarfile.open(path,mode="r|gz") as tar:
   for m in tar:
    if not m.isfile() or not m.name.endswith(".data"): continue
    stream=tar.extractfile(m)
    if stream is None: continue
    for raw in stream:
     if not raw.strip(): continue
     o=json.loads(raw,parse_float=Decimal); ts=int(o["ts"]); act=str(o.get("action","")); records+=1; event_seq=records; actions[act]=actions.get(act,0)+1
     if not (1_700_000_000_000 <= ts < 2_000_000_000_000): raise RuntimeError(f"Unexpected book timestamp unit/value: {ts}")
     if prev is not None and ts<prev: ooo+=1
     if act=="snapshot":
      new_asks={pk(x[0]):Decimal(str(x[1])) for x in o.get("asks",[]) if Decimal(str(x[1]))>0}
      new_bids={pk(x[0]):Decimal(str(x[1])) for x in o.get("bids",[]) if Decimal(str(x[1]))>0}
      # Persist snapshot-to-snapshot/update-state differences separately. They are
      # state resets, not executions, so stage 2 must exclude them from trade matching.
      for side,old_book,new_book in (("ask",asks,new_asks),("bid",bids,new_bids)):
       for k in set(old_book)|set(new_book):
        old_q=old_book.get(k,Decimal(0)); new_q=new_book.get(k,Decimal(0))
        add=max(0.0,new_q-old_q); red=max(0.0,old_q-new_q)
        if add or red:
         w.writerow([event_seq,ts,ts//1000,side,k,add,red,"snapshot_reset"]); snapshot_delta_rows+=1
      asks.clear(); asks.update(new_asks); bids.clear(); bids.update(new_bids)
      best_a=min((Decimal(x) for x in asks),default=None); best_b=max((Decimal(x) for x in bids),default=None); snaps+=1
     elif act=="update":
      updates+=1
      for side,book,levels in (("ask",asks,o.get("asks",[])),("bid",bids,o.get("bids",[]))):
       for x in levels:
        if len(x)<2: continue
        k=pk(x[0]); new=Decimal(str(x[1])); old=book.get(k,Decimal(0))
        add=max(0.0,new-old); red=max(0.0,old-new)
        if add or red:
         w.writerow([event_seq,ts,ts//1000,side,k,add,red,"update"]); update_delta_rows+=1
        px=Decimal(k)
        if new>0:
         book[k]=new
         if side=="ask" and (best_a is None or px<best_a): best_a=px
         if side=="bid" and (best_b is None or px>best_b): best_b=px
        else:
         book.pop(k,None)
         if side=="ask" and best_a==px: best_a=min((Decimal(z) for z in asks),default=None)
         if side=="bid" and best_b==px: best_b=max((Decimal(z) for z in bids),default=None)
     else: raise RuntimeError(f"Unexpected action {act!r}")
     valid_mid=best_a is not None and best_b is not None and best_a>best_b
     mid=(best_a+best_b)/2 if valid_mid else None
     ew.writerow([event_seq,ts,ts//1000,act,pk(best_b) if best_b is not None else "",pk(best_a) if best_a is not None else "",pk(mid) if mid is not None else ""])
     if mid is not None: mid_by_sec[ts//1000]=float(mid)
     else: mid_by_sec.pop(ts//1000,None)
     prev=ts
 with mid_path.open("w",newline="",encoding="utf-8") as mf:
  mw=csv.writer(mf); mw.writerow(["sec","mid"])
  for sec,mid in sorted(mid_by_sec.items()): mw.writerow([sec,mid])
 meta={"date_utc":a.date,"book_archive":rel,"records":records,"snapshots":snaps,"updates":updates,"actions":actions,"out_of_order_timestamps":ooo,"delta_file_bytes":delta_path.stat().st_size,"event_state_file_bytes":event_path.stat().st_size,"snapshot_delta_rows":snapshot_delta_rows,"update_delta_rows":update_delta_rows,"midpoint_rows":len(mid_by_sec),"first_valid_midpoint_sec":min(mid_by_sec) if mid_by_sec else None,"last_valid_midpoint_sec":max(mid_by_sec) if mid_by_sec else None,"stage":"book_replay_persisted"}
 (out/"stage1_metadata.json").write_text(json.dumps(meta,indent=2))
 print(json.dumps(meta,indent=2),flush=True)
 if ooo: raise RuntimeError("Out-of-order timestamps: artifact retained for audit, do not match")
if __name__=="__main__": main()
