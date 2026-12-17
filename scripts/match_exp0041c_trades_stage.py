#!/usr/bin/env python3
"""EXP-0041C stage 2: aggregate persisted L2 deltas and match source-0 trades."""
import argparse,csv,io,json,os,zipfile
from pathlib import Path
import duckdb
from huggingface_hub import hf_hub_download
REPO="ndeda/btc-okx-market-data"
TRADE_ARCHIVE="raw/okx/trades/2026/10/BTC-USDT-SWAP-trades-2026-10.zip"
def main():
 p=argparse.ArgumentParser(); p.add_argument("--date",default="2026-10-07"); p.add_argument("--input",default="stage-output"); p.add_argument("--output",default="results"); a=p.parse_args()
 import pandas as pd
 d=pd.Timestamp(a.date,tz="UTC")
 if d.strftime("%Y-%m")!="2026-10": raise ValueError("October 2026 only")
 lo=int(d.timestamp()*1000); hi=lo+86400000
 out=Path(a.output); out.mkdir(parents=True,exist_ok=True); inp=Path(a.input)
 arc=hf_hub_download(repo_id=REPO,repo_type="dataset",filename=TRADE_ARCHIVE,cache_dir="hf-cache",token=os.getenv("HF_TOKEN") or None)
 trade=Path("work/trades_day.csv"); trade.parent.mkdir(parents=True,exist_ok=True); scanned=kept=0; ts_min=None; ts_max=None; bad_ts=0
 with zipfile.ZipFile(arc) as z:
  members=[n for n in z.namelist() if n.lower().endswith(".csv")]
  if len(members)!=1: raise RuntimeError(f"Expected one CSV member: {members}")
  with z.open(members[0]) as raw, trade.open("w",newline="",encoding="utf-8") as dst:
   src=io.TextIOWrapper(raw,encoding="utf-8",newline=""); rd=csv.DictReader(src); fields=rd.fieldnames
   required={"instrument_name","side","price","size","created_time","source"}
   if not required.issubset(set(fields or [])): raise RuntimeError(f"Unexpected trade schema {fields}")
   wr=csv.DictWriter(dst,fieldnames=fields); wr.writeheader()
   for r in rd:
    scanned+=1
    try: ts=int(r["created_time"])
    except: bad_ts+=1; continue
    ts_min=ts if ts_min is None else min(ts_min,ts); ts_max=ts if ts_max is None else max(ts_max,ts)
    if not (1_700_000_000_000 <= ts < 2_000_000_000_000): bad_ts+=1; continue
    if r["instrument_name"]=="BTC-USDT-SWAP" and r["source"]=="0" and lo<=ts<hi and r["side"].lower() in ("buy","sell") and r["price"] and r["size"] and __import__("decimal").Decimal(r["price"])>0 and __import__("decimal").Decimal(r["size"])>0:
     wr.writerow(r); kept+=1
 if kept==0: raise RuntimeError(f"No source-0 day trades retained; timestamp range={ts_min}..{ts_max}, invalid timestamps={bad_ts}. Check schema/time units.")
 con=duckdb.connect("work/match.duckdb"); con.execute("SET threads=2"); con.execute("SET memory_limit='6GB'")
 tp=str(trade.resolve()).replace("'","''"); bp=str((inp/"book_deltas.csv.gz").resolve()).replace("'","''"); mp=str((inp/"book_midpoints.csv").resolve()).replace("'","''")
 con.execute(f"""CREATE VIEW t AS SELECT CAST(created_time AS BIGINT) ts_ms, CAST(price AS DECIMAL(38,18)) price, lower(side) side, CAST(size AS DECIMAL(38,18)) qty FROM read_csv('{tp}',header=true,all_varchar=true)""")
 con.execute(f"""CREATE VIEW b AS SELECT CAST(ts_ms AS BIGINT) ts_ms,CAST(sec AS BIGINT) sec,side,CAST(price AS DECIMAL(38,18)) price,CAST(add_qty AS DECIMAL(38,18)) add_qty,CAST(reduce_qty AS DECIMAL(38,18)) reduce_qty,event_type FROM read_csv('{bp}',header=true,all_varchar=true) WHERE event_type='update'""")
 con.execute(f"""CREATE VIEW m AS SELECT CAST(sec AS BIGINT) sec,CAST(mid AS DOUBLE) mid FROM read_csv('{mp}',header=true,all_varchar=true)""")
 # Decimal canonicalisation is done at extraction; DuckDB joins exact string keys.
 con.execute("""COPY (
  WITH bsec AS (
    SELECT sec,side,price,sum(add_qty) gross_add,sum(reduce_qty) gross_reduce,count(*) updates
    FROM b GROUP BY 1,2,3
  ),
  bms AS (
    SELECT ts_ms,sec,side,price,sum(reduce_qty) reduce_qty
    FROM b GROUP BY 1,2,3,4
  ),
  ta AS (
    SELECT ts_ms,CAST(floor(ts_ms/1000.0) AS BIGINT) sec,
      CASE WHEN lower(side)='buy' THEN 'ask' ELSE 'bid' END side,
      price,sum(qty) trade_qty,count(*) trades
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
  joined AS (
    SELECT bsec.*,coalesce(ts.trade_qty,0) same_sec_trade_qty,
      coalesce(exact.matched_exact_ms,0) matched_exact_ms
    FROM bsec
    LEFT JOIN ts ON bsec.sec=ts.sec AND bsec.side=ts.side AND bsec.price=ts.price
    LEFT JOIN exact ON bsec.sec=exact.sec AND bsec.side=exact.side AND bsec.price=exact.price
  )
  SELECT *,least(gross_reduce,same_sec_trade_qty) matched_same_sec,
    greatest(0,gross_reduce-same_sec_trade_qty) unmatched_same_sec
  FROM joined
 ) TO '""" + str((out/"price_level_matches.csv.gz").resolve()).replace("'","''") + """' (HEADER,DELIMITER ',',COMPRESSION GZIP)""")
 con.execute("""COPY (
  WITH e AS (SELECT sec,side,sum(gross_add) gross_add,sum(gross_reduce) gross_reduce,
   sum(matched_same_sec) matched_same_sec,sum(unmatched_same_sec) unmatched_same_sec,
   sum(matched_exact_ms) matched_exact_ms,count(*) price_levels_changed
   FROM read_csv_auto('""" + str((out/"price_level_matches.csv.gz").resolve()).replace("'","''") + """',header=true) GROUP BY 1,2)
  SELECT e.*,m.mid,CASE WHEN e.gross_reduce>0 THEN e.matched_same_sec/e.gross_reduce ELSE NULL END match_ratio_same_sec,
   CASE WHEN e.gross_reduce>0 THEN e.matched_exact_ms/e.gross_reduce ELSE NULL END match_ratio_exact_ms
  FROM e LEFT JOIN m USING(sec)
 ) TO '""" + str((out/"side_second_summary.csv").resolve()).replace("'","''") + """' (HEADER,DELIMITER ',')""")
 totals=con.execute("SELECT sum(gross_reduce),sum(matched_same_sec),sum(unmatched_same_sec),sum(matched_exact_ms),count(*) FROM read_csv_auto(?)",[str(out/"price_level_matches.csv.gz")]).fetchone()
 con.close()
 meta={"date_utc":a.date,"trade_archive":TRADE_ARCHIVE,"monthly_trade_rows_scanned":scanned,"source0_day_trade_rows":kept,"created_time_min":ts_min,"created_time_max":ts_max,"invalid_or_non_ms_timestamps":bad_ts,"created_time_min":ts_min,"created_time_max":ts_max,"invalid_or_non_ms_timestamps":bad_ts,"gross_book_reductions_native_units":str(totals[0]) if totals[0] is not None else None,"matched_same_second_native_units":str(totals[1]) if totals[1] is not None else None,"unmatched_same_second_residual_native_units":str(totals[2]) if totals[2] is not None else None,"matched_exact_ms_native_units":str(totals[3]) if totals[3] is not None else None,"price_level_rows":totals[4],"same_second_match_ratio_pct":float(100*totals[1]/totals[0]) if totals[0] else None,"exact_ms_match_ratio_pct":float(100*totals[3]/totals[0]) if totals[0] else None,"stage":"matching_complete","limitations":["same-second overlap is not causal proof","trade volume is joined once per second/side/price; exact-millisecond reductions are independently aggregated before matching","unmatched residual is ambiguous, not cancellation","source-0 prints only; RPI excluded","native units assumed comparable but require independent contract-unit validation","later same-price additions/replenishment and forward-price outcomes are not yet computed"]}
 (out/"stage2_metadata.json").write_text(json.dumps(meta,indent=2)); print(json.dumps(meta,indent=2),flush=True)
if __name__=="__main__": main()
