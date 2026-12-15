#!/usr/bin/env python3
"""EXP-0011: match public taker trades to reconstructed 5000L book updates.

The archive is one-second sampled L2 state data with periodic full snapshots
and incremental updates. This produces net-liquidity residual proxies, not
order-by-order cancellation or replenishment truth.
"""
from __future__ import annotations
import argparse, bisect, csv, json, zipfile, tarfile
from collections import defaultdict
from pathlib import Path
import numpy as np
import pandas as pd
from huggingface_hub import hf_hub_download

REPO="ndeda/btc-okx-market-data"
BANDS=[1,2,5,10,25]
WINDOWS=[("pre_300s",-300000,0),("pre_60s",-60000,0),("pre_10s",-10000,0),
         ("post_60s",0,60000),("post_300s",0,300000)]

def merge_event_windows(events):
    raw=sorted([(int(r.entry_ms)-300000,int(r.entry_ms)+300000,int(r.event_id))
                for r in events.itertuples()])
    merged=[]
    for lo,hi,eid in raw:
        if merged and lo<=merged[-1][1]:
            merged[-1]=(merged[-1][0],max(merged[-1][1],hi),merged[-1][2]+[eid])
        else:
            merged.append((lo,hi,[eid]))
    starts=[x[0] for x in merged]
    return merged,starts

def find_event_ids(ts,merged,starts):
    i=bisect.bisect_right(starts,ts)-1
    if i>=0 and ts<=merged[i][1]:
        return merged[i][2]
    return []

def load_taker_trades(events, output_dir):
    merged,starts=merge_event_windows(events)
    path=hf_hub_download(repo_id=REPO,repo_type="dataset",
        filename="raw/okx/trades/2026/10/BTC-USDT-SWAP-trades-2026-10.zip",token=None)
    trade_agg=defaultdict(lambda:[0.0,0])
    source_counts=defaultdict(int)
    rows=0; kept=0; out_of_order=0; prev_ts=None
    with zipfile.ZipFile(path) as zf:
        member=next(n for n in zf.namelist() if n.endswith(".csv"))
        with zf.open(member,"r") as f:
            header=f.readline()
            for line in f:
                if not line.strip(): continue
                parts=line.rstrip(b"\r\n").split(b",")
                if len(parts)<7: continue
                ts=int(parts[5]); rows+=1
                if prev_ts is not None and ts<prev_ts: out_of_order+=1
                prev_ts=ts
                source=int(parts[6])
                source_counts[source]+=1
                ids=find_event_ids(ts,merged,starts)
                if not ids: continue
                side=parts[2].decode()
                price=round(float(parts[3]),8)
                size=float(parts[4])
                sec=ts//1000*1000
                kept+=1
                for eid in ids:
                    key=(eid,sec,price,side,source)
                    trade_agg[key][0]+=size
                    trade_agg[key][1]+=1
    rows_out=[{"event_id":k[0],"second_ms":k[1],"price":k[2],"taker_side":k[3],
               "source":k[4],"trade_qty":v[0],"trade_count":v[1]} for k,v in trade_agg.items()]
    trades=pd.DataFrame(rows_out)
    out=Path(output_dir); out.mkdir(parents=True,exist_ok=True)
    trades.to_csv(out/"event_taker_trades_by_price_second.csv",index=False)
    meta={"archive":"raw/okx/trades/2026/10/BTC-USDT-SWAP-trades-2026-10.zip",
          "archive_compressed_bytes":Path(path).stat().st_size,"archive_rows_scanned":rows,
          "trade_rows_inside_event_windows":kept,"aggregated_trade_keys":len(trades),
          "source_row_counts":{str(k):v for k,v in source_counts.items()},
          "timestamp_out_of_order_rows":out_of_order,
          "event_windows_utc":[{"event_id":int(r.event_id),"entry_ms":int(r.entry_ms),
            "entry_utc":str(r.entry_utc),"window_start_ms":int(r.entry_ms)-300000,
            "window_end_ms":int(r.entry_ms)+300000} for r in events.itertuples()],
          "unit":"OKX documents public SWAP trade size in contracts; source 0 is normal and source 1 is RPI.",
          "caveat":"RPI source trades are kept separate from normal displayed-book matching."}
    (out/"trade_extraction_metadata.json").write_text(json.dumps(meta,indent=2))
    return trades,meta

def update_side(book,levels,side,changes):
    for item in levels:
        if len(item)<2: continue
        price=round(float(item[0]),8)
        new_qty=float(item[1])
        new_count=int(float(item[2])) if len(item)>2 else 0
        old_qty,old_count=book.get(price,(0.0,0))
        if new_qty<=0:
            book.pop(price,None)
            stored_qty,stored_count=0.0,0
        else:
            book[price]=(new_qty,new_count)
            stored_qty,stored_count=new_qty,new_count
        delta=stored_qty-old_qty
        if delta!=0 or stored_count!=old_count:
            changes.append((side,price,old_qty,stored_qty,delta,old_count,stored_count))

def reconstruct_event_book(events,dates,output_dir):
    merged,starts=merge_event_windows(events)
    changes_rows=[]; mids=[]; metadata=[]
    for date in dates:
        rel=f"raw/okx/orderbook_5000/2026/10/BTC-USDT-SWAP-L2orderbook-5000lv-{date}.tar.gz"
        local=hf_hub_download(repo_id=REPO,repo_type="dataset",filename=rel,token=None)
        asks={}; bids={}; total=snaps=updates=outorder=0; previous_ts=None
        with tarfile.open(local,mode="r|gz") as archive:
            for member in archive:
                if not member.isfile() or not member.name.endswith(".data"): continue
                stream=archive.extractfile(member)
                if stream is None: continue
                for line in stream:
                    if not line.strip(): continue
                    obj=json.loads(line); ts=int(obj["ts"]); action=obj.get("action","")
                    total+=1
                    if previous_ts is not None and ts<previous_ts: outorder+=1
                    previous_ts=ts
                    ids=find_event_ids(ts,merged,starts)
                    if action=="snapshot":
                        asks={}; bids={}
                        for x in obj.get("asks",[]):
                            p=round(float(x[0]),8); q=float(x[1]); c=int(float(x[2])) if len(x)>2 else 0
                            if q>0: asks[p]=(q,c)
                        for x in obj.get("bids",[]):
                            p=round(float(x[0]),8); q=float(x[1]); c=int(float(x[2])) if len(x)>2 else 0
                            if q>0: bids[p]=(q,c)
                        snaps+=1
                        if ids and asks and bids:
                            mid=(min(asks)+max(bids))/2
                            for eid in ids: mids.append({"event_id":eid,"second_ms":ts//1000*1000,"ts":ts,"mid":mid,"action":"snapshot"})
                        continue
                    if action!="update": raise ValueError(f"Unexpected action {action}")
                    updates+=1
                    changes=[]
                    update_side(asks,obj.get("asks",[]),"ask",changes)
                    update_side(bids,obj.get("bids",[]),"bid",changes)
                    if not ids or not asks or not bids: continue
                    mid=(min(asks)+max(bids))/2
                    sec=ts//1000*1000
                    for eid in ids:
                        mids.append({"event_id":eid,"second_ms":sec,"ts":ts,"mid":mid,"action":"update"})
                        for side,price,oldq,newq,delta,oldc,newc in changes:
                            dist=(price/mid-1)*10000 if side=="ask" else (mid-price)/mid*10000
                            if dist>BANDS[-1]: continue
                            changes_rows.append({"event_id":eid,"second_ms":sec,"ts":ts,
                              "book_side":side,"price":price,"distance_bps":dist,
                              "old_qty":oldq,"new_qty":newq,"delta_qty":delta,
                              "old_order_count":oldc,"new_order_count":newc,
                              "delta_order_count":newc-oldc,"mid":mid})
        metadata.append({"date":date,"archive":rel,"compressed_bytes":Path(local).stat().st_size,
                         "records":total,"snapshots":snaps,"updates":updates,
                         "out_of_order_timestamps":outorder})
    out=Path(output_dir); out.mkdir(parents=True,exist_ok=True)
    book=pd.DataFrame(changes_rows); mid=pd.DataFrame(mids)
    book.to_csv(out/"event_book_level_changes.csv",index=False)
    mid.to_csv(out/"event_book_mid_series.csv",index=False)
    (out/"book_reconstruction_metadata.json").write_text(json.dumps(metadata,indent=2))
    return book,mid,metadata

def build_summaries(events,trades,book,mids,output_dir):
    if trades.empty: raise ValueError("No taker trades were extracted")
    if book.empty: raise ValueError("No book changes were extracted")
    # Match normal taker executions to the corresponding visible side of the book.
    normal=trades[trades.source==0].copy()
    normal["book_side"]=normal.taker_side.map({"buy":"ask","sell":"bid"})
    # Guard the join schema explicitly: omitting book_side here previously caused
    # a KeyError after the expensive trade and book extraction had completed.
    required_trade_cols=["event_id","second_ms","price","book_side","trade_qty","trade_count"]
    missing=[c for c in required_trade_cols if c not in normal.columns]
    if missing:
        raise ValueError(f"Trade/book matching is missing required columns: {missing}")
    # Book can update the same price several times inside one second. Trades
    # are aggregated by second, so aggregate book deltas to the same key first;
    # otherwise the same trade quantity would be duplicated across update rows.
    book_match=(book.groupby(["event_id","second_ms","price","book_side"],as_index=False)
        .agg(distance_bps=("distance_bps","last"),old_qty=("old_qty","first"),
             new_qty=("new_qty","last"),delta_qty=("delta_qty","sum"),
             old_order_count=("old_order_count","first"),new_order_count=("new_order_count","last"),
             delta_order_count=("delta_order_count","sum"),mid=("mid","last")))
    match=book_match.merge(normal[required_trade_cols],
      on=["event_id","second_ms","price","book_side"],how="left")
    match["trade_qty"]=match.trade_qty.fillna(0.0)
    match["trade_count"]=match.trade_count.fillna(0).astype(int)
    match["net_nontrade_change_qty"]=match.delta_qty+match.trade_qty
    match["net_add_qty"]=match.net_nontrade_change_qty.clip(lower=0)
    match["net_withdrawal_qty"]=(-match.net_nontrade_change_qty).clip(lower=0)
    match["trade_touched_level"]=match.trade_qty>0
    # Join each print to the reconstructed mid in its one-second bucket.
    mids=mids.sort_values(["event_id","second_ms","ts"]).drop_duplicates(["event_id","second_ms"],keep="last")
    trade_mid=trades.merge(mids[["event_id","second_ms","mid"]],on=["event_id","second_ms"],how="left")
    trade_mid["distance_bps"]=np.where(trade_mid.taker_side.eq("buy"),
       (trade_mid.price/trade_mid.mid-1)*10000,(trade_mid.mid/trade_mid.price-1)*10000)
    # Only events actually present in this extraction are summarized.
    present=set(trades.event_id.unique()) & set(book.event_id.unique())
    events=events[events.event_id.isin(present)].copy()
    summaries=[]
    for e in events.itertuples():
        eid=int(e.event_id); entry=int(e.entry_ms)
        for name,start,end in WINDOWS:
            lo,hi=entry+start,entry+end
            t=trade_mid[(trade_mid.event_id==eid)&(trade_mid.second_ms>=lo)&(trade_mid.second_ms<hi)]
            b=match[(match.event_id==eid)&(match.second_ms>=lo)&(match.second_ms<hi)]
            m=mids[(mids.event_id==eid)&(mids.second_ms>=lo)&(mids.second_ms<hi)]
            rec={"event_id":eid,"entry_ms":entry,"split":e.split,
                 "net_after_spread_cost_and_funding_estimate":e.net_after_spread_cost_and_funding_estimate,
                 "window":name,"trade_records":int(t.trade_count.sum()),
                 "mid_first":float(m.mid.iloc[0]) if len(m) else np.nan,
                 "mid_last":float(m.mid.iloc[-1]) if len(m) else np.nan,
                 "mid_move_bps":float((m.mid.iloc[-1]/m.mid.iloc[0]-1)*10000) if len(m)>1 else np.nan,
                 "mid_range_bps":float((m.mid.max()-m.mid.min())/m.mid.iloc[0]*10000) if len(m) else np.nan}
            for source,label in [(0,"normal"),(1,"rpi")]:
                ts=t[t.source==source]
                for taker_side in ["buy","sell"]:
                    ss=ts[ts.taker_side==taker_side]
                    rec[f"{label}_{taker_side}_qty_total"]=float(ss.trade_qty.sum())
                    rec[f"{label}_{taker_side}_trade_count"]=int(ss.trade_count.sum())
                    for band in BANDS:
                        rec[f"{label}_{taker_side}_qty_{band}bps"]=float(ss.loc[ss.distance_bps<=band,"trade_qty"].sum())
            for book_side in ["ask","bid"]:
                bb=b[b.book_side==book_side]
                rec[f"{book_side}_book_delta_qty_all_levels"]=float(bb.delta_qty.sum())
                rec[f"{book_side}_matched_taker_qty_all_levels"]=float(bb.trade_qty.sum())
                rec[f"{book_side}_net_nontrade_change_all_levels"]=float(bb.net_nontrade_change_qty.sum())
                rec[f"{book_side}_order_count_delta_all_levels"]=int(bb.delta_order_count.sum())
                for band in BANDS:
                    q=bb[bb.distance_bps<=band]
                    touched=q[q.trade_touched_level]
                    untouched=q[~q.trade_touched_level]
                    rec[f"{book_side}_net_add_{band}bps_all_levels"]=float(q.net_add_qty.sum())
                    rec[f"{book_side}_net_withdrawal_{band}bps_all_levels"]=float(q.net_withdrawal_qty.sum())
                    rec[f"{book_side}_matched_trade_qty_{band}bps"]=float(touched.trade_qty.sum())
                    rec[f"{book_side}_touched_net_add_{band}bps"]=float(touched.net_add_qty.sum())
                    rec[f"{book_side}_touched_net_withdrawal_{band}bps"]=float(touched.net_withdrawal_qty.sum())
                    rec[f"{book_side}_untouched_net_add_{band}bps"]=float(untouched.net_add_qty.sum())
                    rec[f"{book_side}_untouched_net_withdrawal_{band}bps"]=float(untouched.net_withdrawal_qty.sum())
                    den=rec[f"{book_side}_matched_trade_qty_{band}bps"]
                    rec[f"{book_side}_touched_add_to_trade_ratio_{band}bps"]=rec[f"{book_side}_touched_net_add_{band}bps"]/den if den else np.nan
                    rec[f"{book_side}_touched_withdrawal_to_trade_ratio_{band}bps"]=rec[f"{book_side}_touched_net_withdrawal_{band}bps"]/den if den else np.nan
            normal_sell=rec["normal_sell_qty_5bps"]
            normal_buy=rec["normal_buy_qty_5bps"]
            rec["normal_flow_imbalance_5bps"]=(normal_buy-normal_sell)/(normal_buy+normal_sell) if normal_buy+normal_sell else np.nan
            summaries.append(rec)
    summary=pd.DataFrame(summaries)
    out=Path(output_dir)
    match.to_csv(out/"book_trade_price_second_match.csv",index=False)
    trade_mid.to_csv(out/"event_trade_flow_with_mid.csv",index=False)
    summary.to_csv(out/"event_absorption_replenishment_summary.csv",index=False)
    # Winner/loser comparisons are descriptive only; report sample sizes explicitly.
    diag=[]
    features=["normal_buy_qty_5bps","normal_sell_qty_5bps","rpi_buy_qty_5bps","rpi_sell_qty_5bps",
      "bid_touched_net_add_5bps","bid_touched_net_withdrawal_5bps",
      "ask_touched_net_add_5bps","ask_touched_net_withdrawal_5bps",
      "bid_touched_add_to_trade_ratio_5bps","ask_touched_add_to_trade_ratio_5bps",
      "normal_flow_imbalance_5bps","mid_move_bps","mid_range_bps"]
    for (split,window),g in summary[summary.window.isin(["pre_300s","pre_60s","pre_10s"])].groupby(["split","window"]):
        for feature in features:
            if feature not in g: continue
            w=g.loc[g.net_after_spread_cost_and_funding_estimate>0,feature].dropna()
            l=g.loc[g.net_after_spread_cost_and_funding_estimate<=0,feature].dropna()
            if len(w) and len(l):
                diag.append({"split":split,"window":window,"feature":feature,
                  "winner_n":len(w),"winner_median":w.median(),"loser_n":len(l),"loser_median":l.median()})
    pd.DataFrame(diag).to_csv(out/"winner_loser_footprint_diagnostics.csv",index=False)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--events",required=True)
    ap.add_argument("--dates",required=True,help="Comma-separated UTC dates")
    ap.add_argument("--output",default="research-output/exp0011")
    args=ap.parse_args()
    out=Path(args.output); out.mkdir(parents=True,exist_ok=True)
    events=pd.read_csv(args.events)
    events["entry_ms"]=events.entry_sec.astype("int64")*1000
    events["entry_utc"]=pd.to_datetime(events.entry_ms,unit="ms",utc=True)
    events=events.sort_values("entry_ms").reset_index(drop=True)
    events["event_id"]=np.arange(len(events))
    dates=[x.strip() for x in args.dates.split(",") if x.strip()]
    events=events[events.entry_utc.dt.strftime("%Y-%m-%d").isin(dates)].copy()
    if events.empty: raise ValueError("No frozen Candidate A events in selected dates")
    trades,trade_meta=load_taker_trades(events,out)
    book,mids,book_meta=reconstruct_event_book(events,dates,out)
    build_summaries(events,trades,book,mids,out)
    meta={"experiment":"EXP-0011 matched taker trades and 5000-level book changes",
      "selected_dates":dates,"selected_events":len(events),"trade_extraction":trade_meta,
      "book_reconstruction":book_meta,
      "interpretation_warning":"net_nontrade_change_qty = displayed book size change + matched normal taker trade quantity at the same price/second. Positive is net additions beyond observed executions; negative is net withdrawals beyond observed executions. This is a residual proxy, not exact cancellations or order-level replenishment.",
      "sampling_warning":"5000-level archive is reconstructed from one-second updates and periodic full snapshots; sub-second queue sequencing is not observable.",
      "rpi_warning":"RPI source trades are reported separately because they are not assumed to consume the standard visible L2 book."}
    (out/"exp0011_metadata.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps({"events":len(events),"trades":len(trades),"book_changes":len(book),"mid_rows":len(mids),
      "summary_rows":len(pd.read_csv(out/"event_absorption_replenishment_summary.csv"))},indent=2))

if __name__=="__main__": main()
