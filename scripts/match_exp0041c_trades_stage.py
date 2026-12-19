#!/usr/bin/env python3
"""EXP-0041C stage 2: bounded-memory hourly matching of source-0 trades to L2 updates."""
import argparse,csv,gzip,json,os,zipfile
from contextlib import ExitStack
from datetime import datetime,timezone
from decimal import Decimal
from pathlib import Path
from huggingface_hub import hf_hub_download

REPO="ndeda/btc-okx-market-data"
TRADE_ARCHIVE="raw/okx/trades/2026/10/BTC-USDT-SWAP-trades-2026-10.zip"
HOURS=24

def quote_path(path):
    return str(Path(path).resolve()).replace("'","''")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--date",default="2026-10-07")
    p.add_argument("--input",default="stage-output")
    p.add_argument("--output",default="results")
    a=p.parse_args()
    day=datetime.strptime(a.date,"%Y-%m-%d").replace(tzinfo=timezone.utc)
    if day.strftime("%Y-%m")!="2026-10": raise ValueError("October 2026 only")
    lo=int(day.timestamp()); hi=lo+86400
    out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    inp=Path(a.input)
    work=Path("work"); work.mkdir(exist_ok=True)
    part=work/"hourly"; book_dir=part/"book"; trade_dir=part/"trades"; match_dir=out/"price_level_parts"
    for d in (book_dir,trade_dir,match_dir): d.mkdir(parents=True,exist_ok=True)

    # Load one compact event-state lookup (one row per raw L2 message). The
    # sequence key, not timestamp alone, disambiguates multiple messages sharing a millisecond.
    event_mid={}
    event_last_mid_by_sec={}
    event_state_count=0; event_valid_mid_count=0; event_missing_mid_count=0
    event_duplicate_or_gap_count=0; event_out_of_order_count=0
    previous_seq=0; previous_ts=None
    with gzip.open(inp/"book_event_states.csv.gz","rt",newline="",encoding="utf-8") as ef:
        for er in csv.DictReader(ef):
            seq=int(er["event_seq"]); ts=int(er["ts_ms"]); sec=int(er["sec"]); mid=er["mid"] or ""
            event_state_count+=1
            if seq != previous_seq+1: event_duplicate_or_gap_count+=1
            if previous_ts is not None and ts<previous_ts: event_out_of_order_count+=1
            if mid:
                event_valid_mid_count+=1; event_last_mid_by_sec[sec]=mid
            else:
                event_missing_mid_count+=1; event_last_mid_by_sec.pop(sec,None)
            event_mid[seq]=mid
            previous_seq=seq; previous_ts=ts
    legacy_mid_by_sec={}
    with (inp/"book_midpoints.csv").open("r",newline="",encoding="utf-8") as mf:
        for mr in csv.DictReader(mf):
            legacy_mid_by_sec[int(mr["sec"])]=mr["mid"]
    event_mid_mismatch_count=0
    for sec in set(event_last_mid_by_sec)|set(legacy_mid_by_sec):
        em=event_last_mid_by_sec.get(sec); lm=legacy_mid_by_sec.get(sec)
        if em is None or lm is None or Decimal(em)!=Decimal(lm):
            event_mid_mismatch_count+=1
    event_state_qa={
        "event_state_rows":event_state_count,
        "event_seq_first":1 if event_state_count else None,
        "event_seq_last":previous_seq if event_state_count else None,
        "event_seq_gap_or_duplicate_count":event_duplicate_or_gap_count,
        "timestamp_out_of_order_count":event_out_of_order_count,
        "valid_midpoint_event_rows":event_valid_mid_count,
        "missing_or_invalid_midpoint_event_rows":event_missing_mid_count,
        "legacy_midpoint_rows":len(legacy_mid_by_sec),
        "event_vs_legacy_last_midpoint_mismatch_seconds":event_mid_mismatch_count
    }
    if event_duplicate_or_gap_count or event_out_of_order_count or event_mid_mismatch_count:
        raise RuntimeError(f"Event-state QA failed: {event_state_qa}")
    # Partition live book deltas and attach the contemporaneous post-message midpoint.
    book_counts=[0]*HOURS
    book_input=inp/"book_deltas.csv.gz"
    with ExitStack() as stack:
        writers=[]
        for h in range(HOURS):
            fh=stack.enter_context(gzip.open(book_dir/f"hour_{h:02d}.csv.gz","wt",newline="",encoding="utf-8"))
            w=csv.writer(fh); w.writerow(["event_seq","ts_ms","sec","side","price","add_qty","reduce_qty","event_mid"]); writers.append(w)
        with gzip.open(book_input,"rt",newline="",encoding="utf-8") as src:
            rd=csv.DictReader(src)
            required={"event_seq","ts_ms","sec","side","price","add_qty","reduce_qty","event_type"}
            if not required.issubset(set(rd.fieldnames or [])): raise RuntimeError(f"Unexpected staged book schema: {rd.fieldnames}")
            for r in rd:
                if r["event_type"]!="update": continue
                sec=int(r["sec"])
                if lo<=sec<hi:
                    h=(sec-lo)//3600
                    writers[h].writerow([r["event_seq"],r["ts_ms"],sec,r["side"],r["price"],r["add_qty"],r["reduce_qty"],event_mid.get(int(r["event_seq"]),"")])
                    book_counts[h]+=1

    # Stream the monthly archive once and write only this UTC date's source-0 prints
    # into hourly partitions. This avoids loading the monthly CSV or whole day into RAM.
    arc=hf_hub_download(repo_id=REPO,repo_type="dataset",filename=TRADE_ARCHIVE,cache_dir="hf-cache",token=os.getenv("HF_TOKEN") or None)
    trade_counts=[0]*HOURS
    scanned=kept=bad_ts=0; ts_min=ts_max=None
    with zipfile.ZipFile(arc) as z, ExitStack() as stack:
        members=[n for n in z.namelist() if n.lower().endswith(".csv")]
        if len(members)!=1: raise RuntimeError(f"Expected one CSV member: {members}")
        writers=[]
        for h in range(HOURS):
            fh=stack.enter_context((trade_dir/f"hour_{h:02d}.csv").open("w",newline="",encoding="utf-8"))
            w=csv.writer(fh); w.writerow(["ts_ms","side","price","qty"]); writers.append(w)
        with z.open(members[0]) as raw:
            import io
            rd=csv.DictReader(io.TextIOWrapper(raw,encoding="utf-8",newline=""))
            required={"instrument_name","side","price","size","created_time","source"}
            if not required.issubset(set(rd.fieldnames or [])): raise RuntimeError(f"Unexpected trade schema {rd.fieldnames}")
            for r in rd:
                scanned+=1
                try: ts=int(r["created_time"])
                except (TypeError,ValueError): bad_ts+=1; continue
                ts_min=ts if ts_min is None else min(ts_min,ts)
                ts_max=ts if ts_max is None else max(ts_max,ts)
                if not (1_700_000_000_000<=ts<2_000_000_000_000): bad_ts+=1; continue
                sec=ts//1000
                if not (lo<=sec<hi and r["instrument_name"]=="BTC-USDT-SWAP" and r["source"]=="0" and r["side"].lower() in ("buy","sell")): continue
                try:
                    price=Decimal(r["price"]); qty=Decimal(r["size"])
                except Exception: continue
                if price<=0 or qty<=0: continue
                h=(sec-lo)//3600
                writers[h].writerow([ts,r["side"].lower(),r["price"],r["size"]])
                trade_counts[h]+=1; kept+=1
    if kept==0: raise RuntimeError(f"No source-0 day trades retained; timestamp range={ts_min}..{ts_max}, invalid timestamps={bad_ts}")

    # DuckDB sees at most one UTC hour at a time. External spilling is enabled as
    # an additional safeguard; results are written as independently auditable parts.
    import duckdb
    db=work/"match.duckdb"
    if db.exists(): db.unlink()
    con=duckdb.connect(str(db))
    temp=work/"duckdb_tmp"; temp.mkdir(exist_ok=True)
    con.execute("SET threads=1")
    con.execute("SET preserve_insertion_order=false")
    con.execute("SET memory_limit='3GB'")
    con.execute(f"SET temp_directory='{quote_path(temp)}'")
    hour_rows=[]
    for h in range(HOURS):
        if book_counts[h]==0:
            continue
        bp=quote_path(book_dir/f"hour_{h:02d}.csv.gz")
        tp=quote_path(trade_dir/f"hour_{h:02d}.csv")
        op=quote_path(match_dir/f"hour_{h:02d}.csv.gz")
        con.execute(f"""CREATE OR REPLACE VIEW b AS
          SELECT CAST(event_seq AS BIGINT) event_seq,CAST(ts_ms AS BIGINT) ts_ms,CAST(sec AS BIGINT) sec,side,
            CAST(price AS DECIMAL(38,18)) price,CAST(add_qty AS DECIMAL(38,18)) add_qty,
            CAST(reduce_qty AS DECIMAL(38,18)) reduce_qty,
            TRY_CAST(NULLIF(event_mid, '') AS DECIMAL(38,18)) event_mid
          FROM read_csv('{bp}',header=true,all_varchar=true)""")
        con.execute(f"""CREATE OR REPLACE VIEW t AS
          SELECT CAST(ts_ms AS BIGINT) ts_ms,CAST(CAST(ts_ms AS BIGINT) // 1000 AS BIGINT) sec,
            CASE WHEN lower(side)='buy' THEN 'ask' ELSE 'bid' END side,
            CAST(price AS DECIMAL(38,18)) price,CAST(qty AS DECIMAL(38,18)) qty
          FROM read_csv('{tp}',header=true,all_varchar=true)""")
        con.execute(f"""COPY (
          WITH bsec AS (
            SELECT sec,side,price,sum(add_qty) gross_add,sum(reduce_qty) gross_reduce,count(*) updates,
              sum(CASE WHEN event_mid IS NOT NULL AND abs((price/event_mid-1)*10000)<1 THEN reduce_qty ELSE 0 END) reduce_0_1bps,
              sum(CASE WHEN event_mid IS NOT NULL AND abs((price/event_mid-1)*10000)>=1 AND abs((price/event_mid-1)*10000)<2 THEN reduce_qty ELSE 0 END) reduce_1_2bps,
              sum(CASE WHEN event_mid IS NOT NULL AND abs((price/event_mid-1)*10000)>=2 AND abs((price/event_mid-1)*10000)<5 THEN reduce_qty ELSE 0 END) reduce_2_5bps,
              sum(CASE WHEN event_mid IS NOT NULL AND abs((price/event_mid-1)*10000)>=5 THEN reduce_qty ELSE 0 END) reduce_ge_5bps,
              sum(CASE WHEN event_mid IS NOT NULL THEN reduce_qty ELSE 0 END) reduce_with_valid_mid
            FROM b GROUP BY 1,2,3
          ),
          bms AS (
            SELECT ts_ms,sec,side,price,sum(reduce_qty) reduce_qty
            FROM b GROUP BY 1,2,3,4
          ),
          ta AS (
            SELECT ts_ms,sec,side,price,sum(qty) trade_qty,count(*) trades
            FROM t GROUP BY 1,2,3,4
          ),
          ts AS (SELECT sec,side,price,sum(trade_qty) trade_qty FROM ta GROUP BY 1,2,3),
          exact AS (
            SELECT x.sec,x.side,x.price,
              sum(least(x.reduce_qty,coalesce(t.trade_qty,0))) matched_exact_ms
            FROM bms x LEFT JOIN ta t
              ON t.ts_ms=x.ts_ms AND t.side=x.side AND t.price=x.price
            GROUP BY 1,2,3
          ),
          b_order AS (
            SELECT sec,side,price,ts_ms,reduce_qty,
              sum(reduce_qty) OVER (PARTITION BY sec,side,price ORDER BY ts_ms
                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)-reduce_qty reduce_q_start,
              sum(reduce_qty) OVER (PARTITION BY sec,side,price ORDER BY ts_ms
                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) reduce_q_end
            FROM bms WHERE reduce_qty>0
          ),
          t_order AS (
            SELECT sec,side,price,ts_ms,trade_qty,
              sum(trade_qty) OVER (PARTITION BY sec,side,price ORDER BY ts_ms
                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)-trade_qty trade_q_start,
              sum(trade_qty) OVER (PARTITION BY sec,side,price ORDER BY ts_ms
                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) trade_q_end
            FROM ta WHERE trade_qty>0
          ),
          fifo AS (
            SELECT b.sec,b.side,b.price,
              sum(CASE WHEN t.ts_ms<b.ts_ms THEN greatest(0,least(b.reduce_q_end,t.trade_q_end)-greatest(b.reduce_q_start,t.trade_q_start)) ELSE 0 END) trade_before_book,
              sum(CASE WHEN t.ts_ms>b.ts_ms THEN greatest(0,least(b.reduce_q_end,t.trade_q_end)-greatest(b.reduce_q_start,t.trade_q_start)) ELSE 0 END) book_before_trade,
              sum(CASE WHEN t.ts_ms=b.ts_ms THEN greatest(0,least(b.reduce_q_end,t.trade_q_end)-greatest(b.reduce_q_start,t.trade_q_start)) ELSE 0 END) same_ms_ambiguous
            FROM b_order b JOIN t_order t
              ON b.sec=t.sec AND b.side=t.side AND b.price=t.price
             AND b.reduce_q_start<t.trade_q_end AND t.trade_q_start<b.reduce_q_end
            GROUP BY 1,2,3
          ),
          trade_totals AS (
            SELECT sec,side,price,sum(trade_qty) gross_trade_qty
            FROM ta GROUP BY 1,2,3
          ),
          joined AS (
            SELECT bsec.*,coalesce(ts.trade_qty,0) same_sec_trade_qty,
              coalesce(exact.matched_exact_ms,0) matched_exact_ms,
              coalesce(fifo.trade_before_book,0) fifo_trade_before_book,
              coalesce(fifo.book_before_trade,0) fifo_book_before_trade,
              coalesce(fifo.same_ms_ambiguous,0) fifo_same_ms_ambiguous,
              coalesce(fifo.trade_before_book,0)+coalesce(fifo.book_before_trade,0)+coalesce(fifo.same_ms_ambiguous,0) fifo_matched_total,
              greatest(0,coalesce(bsec.gross_reduce,0)-
                coalesce(fifo.trade_before_book,0)-coalesce(fifo.book_before_trade,0)-coalesce(fifo.same_ms_ambiguous,0)) fifo_unmatched_reduce,
              greatest(0,coalesce(trade_totals.gross_trade_qty,0)-
                coalesce(fifo.trade_before_book,0)-coalesce(fifo.book_before_trade,0)-coalesce(fifo.same_ms_ambiguous,0)) fifo_unmatched_trade
            FROM bsec
            LEFT JOIN ts ON bsec.sec=ts.sec AND bsec.side=ts.side AND bsec.price=ts.price
            LEFT JOIN exact ON bsec.sec=exact.sec AND bsec.side=exact.side AND bsec.price=exact.price
            LEFT JOIN fifo ON bsec.sec=fifo.sec AND bsec.side=fifo.side AND bsec.price=fifo.price
            LEFT JOIN trade_totals ON bsec.sec=trade_totals.sec AND bsec.side=trade_totals.side AND bsec.price=trade_totals.price
          )
          SELECT *,least(gross_reduce,same_sec_trade_qty) matched_same_sec,
            greatest(0,gross_reduce-same_sec_trade_qty) unmatched_same_sec
          FROM joined
        ) TO '{op}' (HEADER,DELIMITER ',',COMPRESSION GZIP)""")
        n=con.execute(f"SELECT count(*) FROM read_csv_auto('{op}',header=true)").fetchone()[0]
        hour_rows.append({"hour_utc":h,"book_update_rows":book_counts[h],"source0_trade_rows":trade_counts[h],"matched_price_level_rows":n})
    parts_glob=quote_path(match_dir/"hour_*.csv.gz")
    summary=quote_path(out/"side_second_summary.csv")
    con.execute(f"""COPY (
      WITH e AS (
        SELECT sec,side,sum(gross_add) gross_add,sum(gross_reduce) gross_reduce,
          sum(matched_same_sec) matched_same_sec,sum(unmatched_same_sec) unmatched_same_sec,
          sum(matched_exact_ms) matched_exact_ms,
          sum(fifo_trade_before_book) fifo_trade_before_book,
          sum(fifo_book_before_trade) fifo_book_before_trade,
          sum(fifo_same_ms_ambiguous) fifo_same_ms_ambiguous,
          sum(fifo_matched_total) fifo_matched_total,
          sum(fifo_unmatched_reduce) fifo_unmatched_reduce,
          sum(fifo_unmatched_trade) fifo_unmatched_trade,count(*) price_levels_changed
        FROM read_csv_auto('{parts_glob}',header=true,union_by_name=true)
        GROUP BY 1,2
      )
      SELECT e.*,m.mid,
        CASE WHEN e.gross_reduce>0 THEN e.matched_same_sec/e.gross_reduce ELSE NULL END match_ratio_same_sec,
        CASE WHEN e.gross_reduce>0 THEN e.matched_exact_ms/e.gross_reduce ELSE NULL END match_ratio_exact_ms
      FROM e LEFT JOIN (
        SELECT CAST(sec AS BIGINT) sec,CAST(mid AS DOUBLE) mid
        FROM read_csv('{quote_path(inp/"book_midpoints.csv")}',header=true,all_varchar=true)
      ) m USING(sec)
    ) TO '{summary}' (HEADER,DELIMITER ',')""")
    totals=con.execute(f"""SELECT sum(gross_reduce),sum(matched_same_sec),sum(unmatched_same_sec),
      sum(matched_exact_ms),count(*),sum(fifo_trade_before_book),sum(fifo_book_before_trade),
      sum(fifo_same_ms_ambiguous),sum(fifo_matched_total),sum(fifo_unmatched_reduce),
      sum(fifo_unmatched_trade),sum(reduce_0_1bps),sum(reduce_1_2bps),
      sum(reduce_2_5bps),sum(reduce_ge_5bps),sum(reduce_with_valid_mid)
      FROM read_csv_auto('{parts_glob}',header=true,union_by_name=true)""").fetchone()
    con.close()
    meta={
      "date_utc":a.date,"trade_archive":TRADE_ARCHIVE,"partitioning":"24 independent UTC-hour partitions",
      "monthly_trade_rows_scanned":scanned,"source0_day_trade_rows":kept,
      "created_time_min":ts_min,"created_time_max":ts_max,"invalid_or_non_ms_timestamps":bad_ts,
      "book_update_rows_partitioned":sum(book_counts),"hourly_partitions":hour_rows,
      "gross_book_reductions_native_units":str(totals[0]) if totals[0] is not None else None,
      "matched_same_second_native_units":str(totals[1]) if totals[1] is not None else None,
      "unmatched_same_second_residual_native_units":str(totals[2]) if totals[2] is not None else None,
      "matched_exact_ms_native_units":str(totals[3]) if totals[3] is not None else None,
      "price_level_rows":totals[4],
      "fifo_temporal_allocation_native_units":{
        "trade_strictly_before_book_reduction":str(totals[5]) if totals[5] is not None else None,
        "book_reduction_strictly_before_trade":str(totals[6]) if totals[6] is not None else None,
        "same_millisecond_ambiguous":str(totals[7]) if totals[7] is not None else None,
        "matched_total":str(totals[8]) if totals[8] is not None else None,
        "unmatched_reduction_residual":str(totals[9]) if totals[9] is not None else None,
        "unmatched_trade_residual":str(totals[10]) if totals[10] is not None else None,
        "allocation_rule":"FIFO cumulative-quantity interval overlap within UTC second, exact price and book side; trade volume is allocated once only"
      },
      "event_time_distance_reductions_native_units":{
        "0_1bps":str(totals[11]) if totals[11] is not None else None,
        "1_2bps":str(totals[12]) if totals[12] is not None else None,
        "2_5bps":str(totals[13]) if totals[13] is not None else None,
        "ge_5bps":str(totals[14]) if totals[14] is not None else None,
        "with_valid_event_mid":str(totals[15]) if totals[15] is not None else None
      },
      "event_state_qa":event_state_qa,
      "same_second_match_ratio_pct":float(100*totals[1]/totals[0]) if totals[0] else None,
      "exact_ms_match_ratio_pct":float(100*totals[3]/totals[0]) if totals[0] else None,
      "stage":"matching_complete",
      "limitations":["same-second overlap is not causal proof","FIFO temporal allocation is a quantity-matching proxy, not order identity or proof that a trade caused a reduction","FIFO allocation pairs cumulative quantity intervals within the same UTC second, exact price and side; sensitivity to alternative pairing rules remains open","same-millisecond matches have ambiguous cross-feed ordering","unmatched residual is ambiguous, not cancellation","source-0 prints only; RPI excluded","native units assumed comparable but require independent contract-unit validation","later same-price additions/replenishment and forward-price outcomes are not yet computed"]
    }
    (out/"stage2_metadata.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps(meta,indent=2),flush=True)

if __name__=="__main__": main()
