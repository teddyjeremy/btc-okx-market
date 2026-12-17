#!/usr/bin/env python3
"""EXP-0041C one-day pilot: price-level L2 changes matched to normal aggressive trades.

This is a parser/schema/measurement pilot, not a strategy test. It compares
same-price, same-second and same-millisecond reductions with public source-0
taker prints. Unmatched reductions remain ambiguous, never labelled cancels.
"""
from __future__ import annotations
import argparse, csv, json, os, tarfile, zipfile
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from huggingface_hub import hf_hub_download

REPO="ndeda/btc-okx-market-data"
TRADE_ARCHIVE="raw/okx/trades/2026/10/BTC-USDT-SWAP-trades-2026-10.zip"

def price_key(v):
    return format(Decimal(str(v)).normalize(),"f")

def apply_snapshot(book, levels):
    book.clear()
    for p,q,*_ in levels:
        pk=price_key(p); q=float(q)
        if q>0: book[pk]=q

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--date",default="2026-10-07")
    ap.add_argument("--output",default="research-output/exp0041c")
    args=ap.parse_args()
    date=pd.Timestamp(args.date,tz="UTC")
    if date.strftime("%Y-%m")!="2026-10": raise ValueError("EXP-0041C is restricted to October 2026")
    start_ms=int(date.timestamp()*1000); end_ms=start_ms+86_400_000
    out=Path(args.output); out.mkdir(parents=True,exist_ok=True)
    rel=f"raw/okx/orderbook_5000/2026/10/BTC-USDT-SWAP-L2orderbook-5000lv-{args.date}.tar.gz"
    print(f"Downloading daily 5000-level book archive: {rel}",flush=True)
    book_archive=hf_hub_download(repo_id=REPO,repo_type="dataset",filename=rel,
      cache_dir="hf-cache",token=os.getenv("HF_TOKEN") or None)
    print(f"Book archive ready ({Path(book_archive).stat().st_size:,} bytes). Downloading October trades archive.",flush=True)
    trade_archive=hf_hub_download(repo_id=REPO,repo_type="dataset",filename=TRADE_ARCHIVE,
      cache_dir="hf-cache",token=os.getenv("HF_TOKEN") or None)
    print(f"Trade archive ready ({Path(trade_archive).stat().st_size:,} bytes). Streaming only {args.date} source-0 rows.",flush=True)
    extracted=Path("work/exp0041c-trades-day.csv"); extracted.parent.mkdir(parents=True,exist_ok=True)
    kept=0; scanned=0
    with zipfile.ZipFile(trade_archive) as z:
        members=[n for n in z.namelist() if n.lower().endswith(".csv")]
        if len(members)!=1: raise RuntimeError(f"Expected one trade CSV member, found {members}")
        with z.open(members[0]) as raw, extracted.open("w",newline="",encoding="utf-8") as dst:
            import io
            src=io.TextIOWrapper(raw,encoding="utf-8",newline="")
            reader=csv.DictReader(src)
            required={"instrument_name","trade_id","side","price","size","created_time","source"}
            if not required.issubset(set(reader.fieldnames or [])):
                raise RuntimeError(f"Unexpected trade CSV header: {reader.fieldnames}")
            writer=csv.DictWriter(dst,fieldnames=reader.fieldnames)
            writer.writeheader()
            for row in reader:
                scanned+=1
                try: ts=int(row["created_time"])
                except (TypeError,ValueError): continue
                if (row["instrument_name"]=="BTC-USDT-SWAP" and row["source"]=="0"
                    and start_ms<=ts<end_ms and row["side"].lower() in ("buy","sell")
                    and row["price"] and row["size"] and float(row["price"])>0 and float(row["size"])>0):
                    writer.writerow(row); kept+=1
                if scanned % 5_000_000 == 0:
                    print(f"Trade CSV scan: {scanned:,} rows; retained {kept:,} pilot-day rows.",flush=True)
    print(f"Trade day extraction complete: scanned {scanned:,}, retained {kept:,}; reading exact decimal prices.",flush=True)
    (out/"progress.json").write_text(json.dumps({"stage":"trade_day_extracted","date_utc":args.date,"trade_csv_rows_scanned":scanned,"source0_trade_rows_retained":kept},indent=2))
    db=duckdb.connect("work/exp0041c.duckdb")
    db.execute("SET threads TO 2")
    db.execute("SET memory_limit='6GB'")
    cp=str(extracted.resolve()).replace("'","''")
    db.execute(f"""
      CREATE OR REPLACE VIEW trades AS
      SELECT CAST(created_time AS BIGINT) ts_ms,
             price, lower(side) side, CAST(size AS DOUBLE) qty
      FROM read_csv('{cp}',header=true,auto_detect=false,
        columns={{'instrument_name':'VARCHAR','trade_id':'VARCHAR','side':'VARCHAR',
        'price':'VARCHAR','size':'VARCHAR','created_time':'BIGINT','source':'VARCHAR'}},
        parallel=true,ignore_errors=false)
      WHERE price<>'' AND CAST(size AS DOUBLE)>0
    """)
    trade_df=db.execute("""
      SELECT ts_ms,price,side,sum(qty) qty,count(*) trade_count
      FROM trades GROUP BY 1,2,3 ORDER BY 1,2,3
    """).fetchdf()
    db.close()
    print(f"Trade aggregation complete: {len(trade_df):,} timestamp/price/side rows. Replaying L2 book.",flush=True)
    (out/"progress.json").write_text(json.dumps({"stage":"trade_aggregation_complete","date_utc":args.date,"source0_trade_rows_retained":kept,"trade_timestamp_price_side_rows":len(trade_df)},indent=2))
    trade_ms=defaultdict(float); trade_sec=defaultdict(float)
    for r in trade_df.itertuples(index=False):
        pk=price_key(r.price); side="ask" if r.side=="buy" else "bid"
        trade_ms[(int(r.ts_ms),pk,side)]+=float(r.qty)
        trade_sec[(int(r.ts_ms)//1000,pk,side)]+=float(r.qty)

    asks={}; bids={}
    best_ask=None; best_bid=None
    changes=defaultdict(lambda:[0.0,0.0,0])
    mid_by_sec={}
    records=snaps=updates=out_of_order=0
    previous_ts=None; actions=defaultdict(int); initial_levels=None
    with tarfile.open(book_archive,mode="r|gz") as archive:
        for member in archive:
            if not member.isfile() or not member.name.endswith(".data"): continue
            stream=archive.extractfile(member)
            if stream is None: continue
            for raw in stream:
                if not raw.strip(): continue
                obj=json.loads(raw,parse_float=Decimal); ts=int(obj["ts"]); action=str(obj.get("action","missing"))
                records+=1; actions[action]+=1
                if previous_ts is not None and ts<previous_ts: out_of_order+=1
                if action=="snapshot":
                    apply_snapshot(asks,obj.get("asks",[])); apply_snapshot(bids,obj.get("bids",[]))
                    best_ask=min((Decimal(p) for p in asks),default=None)
                    best_bid=max((Decimal(p) for p in bids),default=None)
                    snaps+=1
                    if initial_levels is None: initial_levels={"asks":len(asks),"bids":len(bids)}
                elif action=="update":
                    updates+=1
                    for side,book,levels in (("ask",asks,obj.get("asks",[])),("bid",bids,obj.get("bids",[]))):
                        for item in levels:
                            if len(item)<2: continue
                            pk=price_key(item[0]); new=float(item[1]); old=float(book.get(pk,0.0))
                            if new>old: changes[(ts,side,pk)][0]+=new-old
                            elif new<old: changes[(ts,side,pk)][1]+=old-new
                            px=Decimal(pk)
                            if new>0:
                                book[pk]=new
                                if side=="ask" and (best_ask is None or px<best_ask): best_ask=px
                                if side=="bid" and (best_bid is None or px>best_bid): best_bid=px
                            else:
                                book.pop(pk,None)
                                if side=="ask" and best_ask==px:
                                    best_ask=min((Decimal(p) for p in asks),default=None)
                                if side=="bid" and best_bid==px:
                                    best_bid=max((Decimal(p) for p in bids),default=None)
                            changes[(ts,side,pk)][2]+=1
                else: raise RuntimeError(f"Unexpected L2 action {action!r}")
                if best_ask is not None and best_bid is not None:
                    mid_by_sec[ts//1000]=(float(best_ask)+float(best_bid))/2.0
                previous_ts=ts
    print(f"Book replay complete: {records:,} records, {snaps:,} snapshots, {updates:,} updates. Matching price levels.",flush=True)
    (out/"progress.json").write_text(json.dumps({"stage":"book_replay_complete","date_utc":args.date,"source0_trade_rows_retained":kept,"trade_timestamp_price_side_rows":len(trade_df),"book_records_replayed":records,"snapshots":snaps,"updates":updates,"out_of_order_timestamps":out_of_order,"book_seconds_with_mid":len(mid_by_sec)},indent=2))
    # Aggregate millisecond updates to second/price/side and compute two matching strictness levels.
    second=defaultdict(lambda:{"add":0.0,"reduce":0.0,"update_count":0,
       "exact_trade":0.0,"exact_match":0.0})
    for (ts,side,pk),(add,red,n) in changes.items():
        sec=ts//1000; row=second[(sec,side,pk)]
        row["add"]+=add; row["reduce"]+=red; row["update_count"]+=n
        tq=trade_ms.get((ts,pk,side),0.0)
        row["exact_trade"]+=tq
        row["exact_match"]+=min(red,tq)
    level_rows=[]
    for (sec,side,pk),v in second.items():
        tq=trade_sec.get((sec,pk,side),0.0)
        red=v["reduce"]
        level_rows.append({"sec":sec,"side":side,"price":pk,
          "gross_add":v["add"],"gross_reduce":red,"update_count":v["update_count"],
          "normal_aggressive_trade_qty_same_second":tq,
          "matched_reduce_same_second":min(red,tq),
          "unmatched_reduce_residual_same_second":max(0.0,red-tq),
          "normal_aggressive_trade_qty_exact_ms":v["exact_trade"],
          "matched_reduce_exact_ms":v["exact_match"],
          "mid":mid_by_sec.get(sec,np.nan)})
    levels=pd.DataFrame(level_rows)
    if levels.empty: raise RuntimeError("No price-level changes found")
    levels.to_csv(out/f"price_level_changes_{args.date}.csv.gz",index=False,compression="gzip")
    print(f"Price-level table checkpoint saved: {len(levels):,} rows.",flush=True)
    (out/"progress.json").write_text(json.dumps({"stage":"price_level_table_saved","date_utc":args.date,"price_level_change_rows":len(levels),"positive_reduction_rows":int((levels.gross_reduce>0).sum())},indent=2))
    add_map={(int(r.sec),r.side,r.price):float(r.gross_add) for r in levels.itertuples(index=False)}
    event_rows=[]
    for (sec,side),g in levels.groupby(["sec","side"],sort=True):
        reduce=float(g.gross_reduce.sum()); add=float(g.gross_add.sum())
        match_sec=float(g.matched_reduce_same_second.sum())
        match_ms=float(g.matched_reduce_exact_ms.sum())
        # Same-price future additions, only after the event second.
        refill1=refill5=0.0
        for r in g.itertuples(index=False):
            if r.gross_reduce<=0: continue
            refill1+=sum(add_map.get((int(sec)+k,side,r.price),0.0) for k in (1,))
            refill5+=sum(add_map.get((int(sec)+k,side,r.price),0.0) for k in range(1,6))
        mid=mid_by_sec.get(int(sec),np.nan)
        row={"sec":int(sec),"side":side,"mid":mid,"price_levels_changed":len(g),
          "gross_add":add,"gross_reduce":reduce,"matched_reduce_same_second":match_sec,
          "unmatched_reduce_residual_same_second":max(0.0,reduce-match_sec),
          "matched_reduce_exact_ms":match_ms,
          "same_price_add_next_1s":refill1,"same_price_add_next_5s":refill5,
          "matched_reduction_ratio_same_second":match_sec/reduce if reduce else np.nan,
          "matched_reduction_ratio_exact_ms":match_ms/reduce if reduce else np.nan,
          "same_price_refill_ratio_5s":refill5/match_sec if match_sec else np.nan}
        for h in (1,5,15,30,60,300):
            future=mid_by_sec.get(int(sec)+h,np.nan)
            sign=1 if side=="ask" else -1
            row[f"directional_mid_bps_{h}s"]=sign*np.log(future/mid)*10000 if np.isfinite(future) and np.isfinite(mid) and mid>0 and future>0 else np.nan
        event_rows.append(row)
    events=pd.DataFrame(event_rows)
    events.to_csv(out/f"side_second_events_{args.date}.csv.gz",index=False,compression="gzip")
    print(f"Side-second event table saved: {len(events):,} rows.",flush=True)
    (out/"progress.json").write_text(json.dumps({"stage":"event_table_saved","date_utc":args.date,"price_level_change_rows":len(levels),"side_second_event_rows":len(events)},indent=2))
    reductions=levels[levels.gross_reduce>0]
    total_reduce=float(reductions.gross_reduce.sum())
    metadata={
      "experiment":"EXP-0041C one-day price-level trade/book matching pilot",
      "date_utc":args.date,"book_archive":rel,
      "book_archive_bytes":Path(book_archive).stat().st_size,
      "trade_archive":TRADE_ARCHIVE,"trade_archive_bytes":Path(trade_archive).stat().st_size,
      "trade_aggregated_ms_price_side_rows":len(trade_df),
      "trade_source":"source 0 normal public trades only; RPI source 1 excluded",
      "trade_quantity_units":"native OKX trade size; compared to native L2 book size, not converted",
      "book_records_replayed":records,"book_actions":dict(actions),
      "full_snapshots":snaps,"incremental_updates":updates,
      "initial_snapshot_levels":initial_levels,"out_of_order_timestamps":out_of_order,
      "book_price_level_change_rows":len(levels),
      "side_second_event_rows":len(events),
      "price_level_reduction_rows":len(reductions),
      "gross_reduction_native_units":total_reduce,
      "same_second_matched_reduction_native_units":float(reductions.matched_reduce_same_second.sum()),
      "same_second_match_ratio_pct":float(reductions.matched_reduce_same_second.sum()/total_reduce*100) if total_reduce else None,
      "exact_ms_matched_reduction_native_units":float(reductions.matched_reduce_exact_ms.sum()),
      "exact_ms_match_ratio_pct":float(reductions.matched_reduce_exact_ms.sum()/total_reduce*100) if total_reduce else None,
      "unmatched_reduction_residual_native_units":float(reductions.unmatched_reduce_residual_same_second.sum()),
      "coverage_mid_seconds":len(mid_by_sec),
      "first_book_second":min(mid_by_sec) if mid_by_sec else None,
      "last_book_second":max(mid_by_sec) if mid_by_sec else None,
      "limitations":["One-day parser/measurement pilot only; no strategy inference.",
        "Same-price/same-second matching is temporal coincidence, not proof of execution causality.",
        "Exact-millisecond matching is stricter but exchange channel timestamps may differ.",
        "Unmatched reduction residual is ambiguous, not cancellation.",
        "Future same-price additions are replenishment-consistent, not proof of same order, owner or iceberg.",
        "No queue priority, hidden liquidity, order identity, latency or executable fills.",
        "Native contract quantity units are retained; no BTC/USD conversion assumed.",
        "Book update replay order is used; out-of-order timestamps are counted and must be zero or explained."]}
    (out/"metadata.json").write_text(json.dumps(metadata,indent=2,default=str))
    (out/"progress.json").write_text(json.dumps({"stage":"complete","date_utc":args.date,"price_level_change_rows":len(levels),"side_second_event_rows":len(events)},indent=2))
    print(json.dumps(metadata,indent=2,default=str),flush=True)
    if out_of_order: print("WARNING: out-of-order book timestamps; audit before interpreting",flush=True)

if __name__=="__main__": main()
