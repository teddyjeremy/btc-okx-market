#!/usr/bin/env python3
"""One-pass source-0 trade scan and matched-window L2/trade timing audit."""
from __future__ import annotations
import argparse, csv, gzip, json, os, zipfile
from pathlib import Path
from decimal import Decimal
import duckdb
import pandas as pd
from huggingface_hub import hf_hub_download

REPO="ndeda/btc-okx-market-data"
TRADE_ARCHIVE="raw/okx/trades/2026/10/BTC-USDT-SWAP-trades-2026-10.zip"


def sql_paths(paths):
    return "[" + ",".join("'" + str(p.resolve()).replace("'","''") + "'" for p in paths) + "]"


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--samples",required=True)
    ap.add_argument("--windows-root",required=True)
    ap.add_argument("--output",required=True)
    args=ap.parse_args()
    out=Path(args.output); out.mkdir(parents=True,exist_ok=True)
    samples=pd.read_csv(args.samples)
    required={"sample_id","entry_sec","role","family","direction"}
    if not required.issubset(samples.columns): raise ValueError(f"Sample schema missing {sorted(required-set(samples.columns))}")
    if samples.sample_id.duplicated().any(): raise ValueError("Duplicate sample IDs")
    sec_map={}
    for r in samples.itertuples(index=False):
        t=int(r.entry_sec)
        day=t//86400*86400
        lo=max(day,t-60); hi=min(day+86399,t+60)
        for sec in range(lo,hi+1):
            sec_map.setdefault(sec,[]).append(str(r.sample_id))
    arc=hf_hub_download(repo_id=REPO,repo_type="dataset",filename=TRADE_ARCHIVE,
                        cache_dir="hf-cache",token=os.getenv("HF_TOKEN") or None)
    trade_path=out/"source0_window_trades.csv.gz"
    scanned=bad_ts=source0_window=source1_window=bad_values=0
    ts_min=ts_max=None
    with zipfile.ZipFile(arc) as z, gzip.open(trade_path,"wt",newline="",encoding="utf-8") as dst:
        members=[n for n in z.namelist() if n.lower().endswith(".csv")]
        if len(members)!=1: raise RuntimeError(f"Expected one trade CSV member, found {members}")
        w=csv.writer(dst); w.writerow(["sample_id","ts_ms","sec","side","price","qty"])
        with z.open(members[0]) as raw:
            import io
            rd=csv.DictReader(io.TextIOWrapper(raw,encoding="utf-8",newline=""))
            required_trade={"instrument_name","side","price","size","created_time","source"}
            if not required_trade.issubset(set(rd.fieldnames or [])):
                raise RuntimeError(f"Unexpected trade schema: {rd.fieldnames}")
            for r in rd:
                scanned+=1
                if r["instrument_name"]!="BTC-USDT-SWAP": continue
                try: ts=int(r["created_time"])
                except (TypeError,ValueError): bad_ts+=1; continue
                if not (1_700_000_000_000<=ts<2_000_000_000_000): bad_ts+=1; continue
                ts_min=ts if ts_min is None else min(ts_min,ts)
                ts_max=ts if ts_max is None else max(ts_max,ts)
                sec=ts//1000
                sids=sec_map.get(sec)
                if not sids: continue
                src=str(r["source"])
                if src=="1": source1_window+=1; continue
                if src!="0": continue
                side=r["side"].lower()
                if side not in ("buy","sell"): continue
                try:
                    px=Decimal(r["price"]); qty=Decimal(r["size"])
                except Exception: bad_values+=1; continue
                if px<=0 or qty<=0: bad_values+=1; continue
                # Aggressive buys consume asks; aggressive sells consume bids.
                book_side="ask" if side=="buy" else "bid"
                for sid in sids:
                    w.writerow([sid,ts,sec,book_side,str(px),str(qty)])
                    source0_window+=1

    root=Path(args.windows_root)
    update_files=sorted(root.glob("shard*/2026-10-*/window_updates.csv.gz"))
    state_files=sorted(root.glob("shard*/2026-10-*/window_states.csv.gz"))
    depth_files=sorted(root.glob("shard*/2026-10-*/window_start_depth.csv"))
    if not update_files or not state_files or not depth_files:
        raise RuntimeError(f"Missing L2 window files under {root}: updates={len(update_files)} states={len(state_files)} depth={len(depth_files)}")
    con=duckdb.connect()
    con.execute("SET threads=1")
    con.execute("SET preserve_insertion_order=false")
    # GitHub-hosted ubuntu runners have enough headroom for this selected-window join.
    # Keep a spill directory configured below, but avoid the previous 3GB hard ceiling.
    con.execute("SET memory_limit='6GB'")
    tmp=(out/"duckdb_tmp").resolve(); tmp.mkdir(exist_ok=True)
    con.execute("SET temp_directory='"+str(tmp).replace("'","''")+"'")
    up=sql_paths(update_files); st=sql_paths(state_files); dp=sql_paths(depth_files)
    tp="'"+str(trade_path.resolve()).replace("'","''")+"'"
    con.execute(f"""CREATE VIEW state_raw AS SELECT * FROM read_csv({st},header=true,all_varchar=true,union_by_name=true)""")
    con.execute(f"""CREATE VIEW states AS
      SELECT sample_id,role,CAST(event_sec AS BIGINT) event_sec,CAST(sec AS BIGINT) sec,
        CAST(best_bid AS DOUBLE) best_bid,CAST(best_ask AS DOUBLE) best_ask,
        CAST(mid AS DOUBLE) mid,CAST(quote_age_ms AS BIGINT) quote_age_ms
      FROM state_raw WHERE mid<>''""")
    con.execute(f"""CREATE VIEW update_raw AS SELECT * FROM read_csv({up},header=true,all_varchar=true,union_by_name=true)""")
    con.execute(f"""CREATE VIEW updates AS
      SELECT u.sample_id,u.role,u.family,u.direction,CAST(u.event_sec AS BIGINT) event_sec,
        CAST(u.event_seq AS BIGINT) event_seq,CAST(u.ts_ms AS BIGINT) ts_ms,CAST(u.sec AS BIGINT) sec,
        u.side,CAST(u.price AS DOUBLE) price,CAST(u.add_qty AS DOUBLE) add_qty,
        CAST(u.reduce_qty AS DOUBLE) reduce_qty,s.mid,
        abs((CAST(u.price AS DOUBLE)/s.mid-1)*10000) distance_bps,
        CASE WHEN abs((CAST(u.price AS DOUBLE)/s.mid-1)*10000)<1 THEN '0_1'
             WHEN abs((CAST(u.price AS DOUBLE)/s.mid-1)*10000)<2 THEN '1_2'
             WHEN abs((CAST(u.price AS DOUBLE)/s.mid-1)*10000)<5 THEN '2_5'
             WHEN abs((CAST(u.price AS DOUBLE)/s.mid-1)*10000)<10 THEN '5_10'
             ELSE 'ge_10' END band
      FROM update_raw u JOIN states s
        ON u.sample_id=s.sample_id AND CAST(u.sec AS BIGINT)=s.sec
      WHERE s.mid>0""")
    con.execute(f"""CREATE VIEW trade_raw AS SELECT * FROM read_csv_auto({tp},header=true,all_varchar=true)""")
    con.execute(f"""CREATE VIEW trades AS
      SELECT t.sample_id,CAST(t.ts_ms AS BIGINT) ts_ms,CAST(t.sec AS BIGINT) sec,t.side,
        CAST(t.price AS DOUBLE) price,CAST(t.qty AS DOUBLE) qty,s.mid,
        abs((CAST(t.price AS DOUBLE)/s.mid-1)*10000) distance_bps,
        CASE WHEN abs((CAST(t.price AS DOUBLE)/s.mid-1)*10000)<1 THEN '0_1'
             WHEN abs((CAST(t.price AS DOUBLE)/s.mid-1)*10000)<2 THEN '1_2'
             WHEN abs((CAST(t.price AS DOUBLE)/s.mid-1)*10000)<5 THEN '2_5'
             WHEN abs((CAST(t.price AS DOUBLE)/s.mid-1)*10000)<10 THEN '5_10'
             ELSE 'ge_10' END band
      FROM trade_raw t JOIN states s
        ON t.sample_id=s.sample_id AND CAST(t.sec AS BIGINT)=s.sec
      WHERE s.mid>0""")
    # Disjoint secondary windows; the 5-30s primary is reported separately.
    win="""(VALUES ('1_5s',1,5),('6_15s',6,15),('16_30s',16,30),('31_60s',31,60),('5_30s_primary',5,30))"""
    con.execute(f"""CREATE VIEW update_windows AS
      SELECT u.*,CASE WHEN u.sec<u.event_sec THEN 'pre' ELSE 'post' END phase,
        w.window_name window_name
      FROM updates u CROSS JOIN {win} AS w(window_name, lo, hi)
      WHERE u.sec<>u.event_sec AND abs(u.event_sec-u.sec) BETWEEN w.lo AND w.hi""")
    con.execute(f"""CREATE VIEW trade_windows AS
      SELECT t.sample_id,s.role,s.event_sec,t.ts_ms,t.sec,t.side,t.price,t.qty,t.band,
        CASE WHEN t.sec<s.event_sec THEN 'pre' ELSE 'post' END phase,w.window_name window_name
      FROM trades t JOIN states s ON t.sample_id=s.sample_id AND t.sec=s.sec
      CROSS JOIN {win} AS w(window_name, lo, hi)
      WHERE t.sec<>s.event_sec AND abs(s.event_sec-t.sec) BETWEEN w.lo AND w.hi""")
    con.execute("""CREATE VIEW book_sec AS
      SELECT sample_id,role,family,direction,event_sec,sec,phase,window_name,side,band,price,
        sum(add_qty) gross_add,sum(reduce_qty) gross_reduce,min(ts_ms) first_book_ts,max(ts_ms) last_book_ts
      FROM update_windows GROUP BY ALL""")
    con.execute("""CREATE VIEW trade_sec AS
      SELECT sample_id,sec,phase,window_name,side,band,price,
        sum(qty) trade_qty,count(*) trade_count,min(ts_ms) first_trade_ts,max(ts_ms) last_trade_ts
      FROM trade_windows GROUP BY ALL""")
    con.execute("""CREATE VIEW exact_ms AS
      SELECT b.sample_id,b.sec,b.phase,b.window_name,b.side,b.band,b.price,
        sum(least(b.reduce_qty,t.qty)) exact_ms_matched_qty
      FROM (SELECT sample_id,sec,ts_ms,phase,window_name,side,band,price,sum(reduce_qty) reduce_qty
            FROM update_windows GROUP BY ALL) b
      JOIN (SELECT sample_id,sec,ts_ms,phase,window_name,side,band,price,sum(qty) qty
            FROM trade_windows GROUP BY ALL) t
      USING(sample_id,sec,ts_ms,phase,window_name,side,band,price)
      GROUP BY ALL""")
    con.execute("""CREATE VIEW paired_sec AS
      SELECT b.*,coalesce(t.trade_qty,0) same_sec_trade_qty,coalesce(t.trade_count,0) same_sec_trade_count,
        coalesce(least(b.gross_reduce,t.trade_qty),0) same_sec_matched_qty,
        coalesce(e.exact_ms_matched_qty,0) exact_ms_matched_qty,
        CASE WHEN t.trade_qty IS NULL THEN 'no_same_second_same_price_trade'
             WHEN t.last_trade_ts<b.first_book_ts THEN 'trade_before_book_update'
             WHEN t.first_trade_ts>b.last_book_ts THEN 'book_update_before_trade'
             ELSE 'interleaved_or_same_ms_ambiguous' END timing_class
      FROM book_sec b
      LEFT JOIN trade_sec t USING(sample_id,sec,phase,window_name,side,band,price)
      LEFT JOIN exact_ms e USING(sample_id,sec,phase,window_name,side,band,price)""")
    con.execute(f"""COPY (
      SELECT sample_id,role,family,direction,phase,window_name,side,band,
        sum(gross_add) gross_add_native,sum(gross_reduce) gross_reduce_native,
        sum(same_sec_trade_qty) matched_price_side_trade_qty_native,
        sum(same_sec_matched_qty) same_second_overlap_qty_native,
        sum(exact_ms_matched_qty) exact_ms_overlap_qty_native,
        greatest(0,sum(gross_reduce)-sum(same_sec_matched_qty)) unmatched_same_second_reduction_native,
        count(*) book_price_second_groups,
        sum(CASE WHEN timing_class='trade_before_book_update' THEN 1 ELSE 0 END) trade_before_book_groups,
        sum(CASE WHEN timing_class='book_update_before_trade' THEN 1 ELSE 0 END) book_before_trade_groups,
        sum(CASE WHEN timing_class='interleaved_or_same_ms_ambiguous' THEN 1 ELSE 0 END) interleaved_or_same_ms_groups,
        sum(CASE WHEN timing_class='no_same_second_same_price_trade' THEN 1 ELSE 0 END) no_same_second_trade_groups
      FROM paired_sec GROUP BY ALL
    ) TO '{str(out/'book_trade_by_sample_window.csv').replace("'","''")}' (HEADER,DELIMITER ',')""")
    con.execute(f"""COPY (
      SELECT sample_id,role,family,direction,phase,window_name,side,band,
        sum(qty) source0_trade_qty_native,count(*) source0_trade_prints
      FROM trade_windows GROUP BY ALL
    ) TO '{str(out/'source0_flow_by_sample_window.csv').replace("'","''")}' (HEADER,DELIMITER ',')""")
    con.execute(f"""COPY (
      WITH s0 AS (
        SELECT sample_id,first_value(mid) OVER(PARTITION BY sample_id ORDER BY sec) base_mid,
          sec,event_sec,role,mid,best_bid,best_ask,quote_age_ms
        FROM states
      ), x AS (
        SELECT *,CASE WHEN sec<event_sec THEN 'pre' ELSE 'post' END phase,
          abs(event_sec-sec) delta,
          (best_ask-best_bid)/mid*10000 spread_bps,
          (mid/base_mid-1)*10000 mid_move_from_window_start_bps,
          (best_ask/base_mid-1)*10000 ask_distance_from_window_start_bps,
          (best_bid/base_mid-1)*10000 bid_distance_from_window_start_bps
        FROM s0
      ), w AS (
        SELECT * FROM x CROSS JOIN (VALUES ('1_5s',1,5),('6_15s',6,15),('16_30s',16,30),('31_60s',31,60),('5_30s_primary',5,30)) v(window_name,lo,hi)
        WHERE delta BETWEEN lo AND hi
      )
      SELECT sample_id,role,phase,window_name,count(*) state_seconds,
        avg(spread_bps) avg_spread_bps,quantile_cont(spread_bps,0.95) p95_spread_bps,
        avg(mid_move_from_window_start_bps) avg_mid_move_bps,
        avg(ask_distance_from_window_start_bps) avg_ask_distance_bps,
        avg(bid_distance_from_window_start_bps) avg_bid_distance_bps,
        max(quote_age_ms) max_quote_age_ms
      FROM w GROUP BY ALL
    ) TO '{str(out/'quote_retreat_by_sample_window.csv').replace("'","''")}' (HEADER,DELIMITER ',')""")
    con.execute(f"""COPY (SELECT * FROM read_csv({dp},header=true,all_varchar=true,union_by_name=true))
      TO '{str(out/'baseline_depth_by_sample.csv').replace("'","''")}' (HEADER,DELIMITER ',')""")
    counts=con.execute("SELECT count(*),count(DISTINCT sample_id) FROM updates").fetchone()
    tcounts=con.execute("SELECT count(*),count(DISTINCT sample_id) FROM trades").fetchone()
    timing=con.execute("""SELECT timing_class,count(*),sum(gross_reduce) FROM paired_sec WHERE window_name<>'5_30s_primary' GROUP BY 1 ORDER BY 1""").fetchall()
    con.close()
    meta={
      "experiment":"EXP-0045C source0 trade/book matched-window timing",
      "trade_archive":TRADE_ARCHIVE,"monthly_trade_rows_scanned":scanned,
      "invalid_or_non_ms_timestamps":bad_ts,"source0_trade_rows_in_selected_windows":source0_window,
      "source1_rpi_trade_rows_in_selected_windows_excluded":source1_window,
      "invalid_selected_trade_values":bad_values,
      "monthly_btc_trade_timestamp_min_ms":ts_min,"monthly_btc_trade_timestamp_max_ms":ts_max,
      "book_update_rows_loaded":counts[0],"book_sample_ids":counts[1],
      "source0_trade_rows_loaded":tcounts[0],"trade_sample_ids":tcounts[1],
      "timing_group_summary":[{"timing_class":x[0],"groups":x[1],"gross_reduce_native":x[2]} for x in timing],
      "outputs":["book_trade_by_sample_window.csv","source0_flow_by_sample_window.csv",
                 "quote_retreat_by_sample_window.csv","baseline_depth_by_sample.csv",
                 "source0_window_trades.csv.gz"],
      "limitations":["timing_group_summary counts only disjoint secondary windows; the separate 5_30s_primary output intentionally overlaps 6_15s and 16_30s windows","same-second overlap is not causal proof","same-millisecond overlap is ambiguous because cross-feed sequence IDs are unavailable",
                     "unmatched reductions are ambiguous, not cancellation","source1/RPI is excluded from source0 matching",
                     "native units retained; no BTC/notional conversion","no forward outcome analysis in this stage"]
    }
    (out/"metadata.json").write_text(json.dumps(meta,indent=2,default=str))
    print(json.dumps(meta,indent=2,default=str),flush=True)


if __name__=="__main__":
    main()
