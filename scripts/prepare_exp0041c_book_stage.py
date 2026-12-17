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
 asks={}; bids={}; best_a=None; best_b=None; records=snaps=updates=ooo=0; prev=None; actions={}
 delta_path=out/"book_deltas.csv.gz"; mid_path=out/"book_midpoints.csv"; mid_by_sec={}
 import gzip
 with gzip.open(delta_path,"wt",newline="",encoding="utf-8") as gz, mid_path.open("w",newline="",encoding="utf-8") as mf:
  w=csv.writer(gz); w.writerow(["ts_ms","sec","side","price","add_qty","reduce_qty"])
  mw=csv.writer(mf); mw.writerow(["sec","mid"])
  with tarfile.open(path,mode="r|gz") as tar:
   for m in tar:
    if not m.isfile() or not m.name.endswith(".data"): continue
    stream=tar.extractfile(m)
    if stream is None: continue
    for raw in stream:
     if not raw.strip(): continue
     o=json.loads(raw,parse_float=Decimal); ts=int(o["ts"]); act=str(o.get("action","")); records+=1; actions[act]=actions.get(act,0)+1
     if prev is not None and ts<prev: ooo+=1
     if act=="snapshot":
      asks.clear(); bids.clear()
      for x in o.get("asks",[]):
       k=pk(x[0]); q=float(x[1])
       if q>0: asks[k]=q
      for x in o.get("bids",[]):
       k=pk(x[0]); q=float(x[1])
       if q>0: bids[k]=q
      best_a=min((Decimal(x) for x in asks),default=None); best_b=max((Decimal(x) for x in bids),default=None); snaps+=1
     elif act=="update":
      updates+=1
      for side,book,levels in (("ask",asks,o.get("asks",[])),("bid",bids,o.get("bids",[]))):
       for x in levels:
        if len(x)<2: continue
        k=pk(x[0]); new=float(x[1]); old=float(book.get(k,0))
        add=max(0.0,new-old); red=max(0.0,old-new)
        if add or red: w.writerow([ts,ts//1000,side,k,add,red])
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
     if best_a is not None and best_b is not None and best_a>best_b: mid_by_sec[ts//1000]=(float(best_a)+float(best_b))/2
     prev=ts
 with mid_path.open("w",newline="",encoding="utf-8") as mf:\n  mw=csv.writer(mf); mw.writerow(["sec","mid"])\n  for sec,mid in sorted(mid_by_sec.items()): mw.writerow([sec,mid])\n meta={"date_utc":a.date,"book_archive":rel,"records":records,"snapshots":snaps,"updates":updates,"actions":actions,"out_of_order_timestamps":ooo,"delta_file_bytes":delta_path.stat().st_size,"midpoint_rows":len(mid_by_sec),"stage":"book_replay_persisted"}
 (out/"stage1_metadata.json").write_text(json.dumps(meta,indent=2))
 print(json.dumps(meta,indent=2),flush=True)
 if ooo: raise RuntimeError("Out-of-order timestamps: artifact retained for audit, do not match")
if __name__=="__main__": main()
