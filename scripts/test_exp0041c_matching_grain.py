#!/usr/bin/env python3
"""Synthetic regression test for EXP-0041C's no-reuse trade matching grain."""
import duckdb
from pathlib import Path

# Stage 1 must assign a unique sequence before writing either ledger.
stage1_source = Path("scripts/prepare_exp0041c_book_stage.py").read_text(encoding="utf-8")
if "records+=1; event_seq=records;" not in stage1_source:
    raise AssertionError("Stage 1 does not assign event_seq for every raw book message")
stage2_source = Path("scripts/match_exp0041c_trades_stage.py").read_text(encoding="utf-8")
for required in ("fifo_trade_before_book","fifo_book_before_trade","fifo_same_ms_ambiguous","fifo_unmatched_reduce"):
    if required not in stage2_source:
        raise AssertionError(f"Stage 2 does not emit required FIFO temporal field: {required}")

con = duckdb.connect(":memory:")
con.execute("CREATE TABLE b(ts_ms BIGINT, sec BIGINT, side VARCHAR, price DECIMAL(38,18), add_qty DECIMAL(38,18), reduce_qty DECIMAL(38,18))")
con.execute("CREATE TABLE t(ts_ms BIGINT, side VARCHAR, price DECIMAL(38,18), qty DECIMAL(38,18))")
con.execute("""
 INSERT INTO b VALUES
 (1000,1,'ask',100.000000000000000000,0,4),
 (1500,1,'ask',100.000000000000000000,0,6)
""")
con.execute("""
 INSERT INTO t VALUES
 (1000,'buy',100.000000000000000000,2),
 (1200,'buy',100.000000000000000000,5)
""")
row = con.execute("""
 WITH bsec AS (
   SELECT sec,side,price,sum(add_qty) gross_add,sum(reduce_qty) gross_reduce,count(*) updates
   FROM b GROUP BY 1,2,3
 ),
 bms AS (
   SELECT ts_ms,sec,side,price,sum(reduce_qty) reduce_qty
   FROM b GROUP BY 1,2,3,4
 ),
 ta AS (
   SELECT ts_ms,CAST(ts_ms // 1000 AS BIGINT) sec,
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
 SELECT gross_reduce,same_sec_trade_qty,matched_exact_ms,
   least(gross_reduce,same_sec_trade_qty) matched_same_sec,
   greatest(0,gross_reduce-same_sec_trade_qty) unmatched_same_sec
 FROM joined
""").fetchone()
expected = (10.0, 7.0, 2.0, 7.0, 3.0)
if tuple(float(x) for x in row) != expected:
    raise AssertionError(f"matching-grain regression: got {row}, expected {expected}")
print({"synthetic_gross_reduction": row[0], "same_second_trade": row[1],
       "exact_ms_match": row[2], "matched_once": row[3],
       "unmatched_residual": row[4], "status": "PASS"})

# FIFO cumulative-quantity intervals classify strict temporal order without reusing
# trade volume. Same-millisecond matches remain explicitly ambiguous.
fifo_row=con.execute("""
 WITH bms AS (
   SELECT ts_ms,sec,side,price,sum(reduce_qty) reduce_qty
   FROM b GROUP BY 1,2,3,4
 ),
 ta AS (
   SELECT ts_ms,CAST(ts_ms // 1000 AS BIGINT) sec,
     CASE WHEN lower(side)='buy' THEN 'ask' ELSE 'bid' END side,
     price,sum(qty) trade_qty
   FROM t GROUP BY 1,2,3,4
 ),
 bo AS (
   SELECT *,sum(reduce_qty) OVER(PARTITION BY sec,side,price ORDER BY ts_ms
     ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)-reduce_qty q0,
     sum(reduce_qty) OVER(PARTITION BY sec,side,price ORDER BY ts_ms
     ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) q1
   FROM bms
 ),
 to_ AS (
   SELECT *,sum(trade_qty) OVER(PARTITION BY sec,side,price ORDER BY ts_ms
     ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)-trade_qty q0,
     sum(trade_qty) OVER(PARTITION BY sec,side,price ORDER BY ts_ms
     ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) q1
   FROM ta
 ),
 matched AS (
   SELECT b.sec,b.side,b.price,
     sum(CASE WHEN t.ts_ms<b.ts_ms THEN greatest(0,least(b.q1,t.q1)-greatest(b.q0,t.q0)) ELSE 0 END) trade_before_book,
     sum(CASE WHEN t.ts_ms>b.ts_ms THEN greatest(0,least(b.q1,t.q1)-greatest(b.q0,t.q0)) ELSE 0 END) book_before_trade,
     sum(CASE WHEN t.ts_ms=b.ts_ms THEN greatest(0,least(b.q1,t.q1)-greatest(b.q0,t.q0)) ELSE 0 END) same_ms
   FROM bo b JOIN to_ t
     ON b.sec=t.sec AND b.side=t.side AND b.price=t.price
    AND b.q0<t.q1 AND t.q0<b.q1
   GROUP BY 1,2,3
 )
 SELECT trade_before_book,book_before_trade,same_ms,
   trade_before_book+book_before_trade+same_ms matched_total,
   (SELECT sum(reduce_qty) FROM b)-trade_before_book-book_before_trade-same_ms unmatched_reduce,
   (SELECT sum(qty) FROM t)-trade_before_book-book_before_trade-same_ms unmatched_trade
 FROM matched
""").fetchone()
fifo_expected=(3.0,2.0,2.0,7.0,3.0,0.0)
if tuple(float(x) for x in fifo_row)!=fifo_expected:
    raise AssertionError(f"FIFO temporal allocation mismatch: {fifo_row}, expected {fifo_expected}")
print({"fifo_trade_before_book":fifo_row[0],"fifo_book_before_trade":fifo_row[1],
       "fifo_same_ms_ambiguous":fifo_row[2],"fifo_matched_once":fifo_row[3],
       "fifo_unmatched_reduction":fifo_row[4],"fifo_unmatched_trade":fifo_row[5],"status":"PASS"})

# Fractional-quantity precision regression: aggregation must retain exact decimal sums.
con.execute("CREATE TABLE fractional_book(q DECIMAL(38,18))")
con.execute("INSERT INTO fractional_book VALUES (0.100000000000000001), (0.200000000000000002)")
fractional = con.execute("SELECT sum(q) FROM fractional_book").fetchone()[0]
if str(fractional) != "0.300000000000000003":
    raise AssertionError(f"fractional quantity precision lost: {fractional}")
print({"fractional_quantity_sum": str(fractional), "status": "PASS"})

# Integer millisecond-to-second bucketing must handle exact boundaries.
bucket_rows = con.execute("""
 SELECT ts_ms, CAST(ts_ms // 1000 AS BIGINT) sec
 FROM (VALUES (1791331199999::BIGINT), (1791331200000::BIGINT), (1791331200999::BIGINT))
 AS v(ts_ms) ORDER BY ts_ms
""").fetchall()
expected_buckets = [(1791331199999,1791331199),(1791331200000,1791331200),(1791331200999,1791331200)]
if bucket_rows != expected_buckets:
    raise AssertionError(f"millisecond bucket boundary mismatch: {bucket_rows}")
print({"millisecond_bucket_boundary": bucket_rows, "status": "PASS"})
# CSV ingestion uses all_varchar=true; regression-test the exact production cast order.
con.execute("CREATE TABLE raw_trade_timestamp(ts_ms VARCHAR)")
con.execute("INSERT INTO raw_trade_timestamp VALUES ('1791331199999'), ('1791331200000')")
raw_buckets = con.execute("""
 SELECT CAST(ts_ms AS BIGINT) ts_ms,
        CAST(CAST(ts_ms AS BIGINT) // 1000 AS BIGINT) sec
 FROM raw_trade_timestamp ORDER BY ts_ms
""").fetchall()
expected_raw = [(1791331199999,1791331199),(1791331200000,1791331200)]
if raw_buckets != expected_raw:
    raise AssertionError(f"VARCHAR timestamp cast/bucket mismatch: {raw_buckets}")
print({"varchar_timestamp_cast_order": raw_buckets, "status": "PASS"})


# UTC-hour partition boundaries must assign every second to exactly one partition.
day_start = 1791331200
samples = [day_start, day_start + 3599, day_start + 3600, day_start + 86399]
hours = [(sec - day_start) // 3600 for sec in samples]
if hours != [0, 0, 1, 23] or len(set(zip(samples, hours))) != len(samples):
    raise AssertionError(f"hour partition boundary mismatch: {list(zip(samples, hours))}")
print({"utc_hour_partition_boundaries": list(zip(samples, hours)), "status": "PASS"})

# Event-time midpoint join must use unique message sequence, not timestamp alone.
con.execute("CREATE TABLE event_state(event_seq BIGINT, ts_ms BIGINT, mid DECIMAL(38,18))")
con.execute("INSERT INTO event_state VALUES (10,1000,100.0),(11,1000,101.0)")
con.execute("CREATE TABLE event_delta(event_seq BIGINT, price DECIMAL(38,18), reduce_qty DECIMAL(38,18))")
con.execute("INSERT INTO event_delta VALUES (10,100.01,3),(11,100.01,4)")
event_rows=con.execute("""
 SELECT d.event_seq,s.mid,abs((d.price/s.mid-1)*10000) distance_bps,d.reduce_qty
 FROM event_delta d JOIN event_state s USING(event_seq)
 ORDER BY d.event_seq
""").fetchall()
if len(event_rows)!=2 or event_rows[0][1] == event_rows[1][1] or event_rows[0][0] != 10 or event_rows[1][0] != 11:
    raise AssertionError(f"event-sequence midpoint join failed: {event_rows}")
if abs(float(event_rows[0][2])-1.0)>1e-6 or abs(float(event_rows[1][2])-98.0198019802)>1e-6:
    raise AssertionError(f"event-time distance calculation failed: {event_rows}")
print({"same_millisecond_distinct_event_midpoints": [(r[0],str(r[1]),float(r[2])) for r in event_rows], "status":"PASS"})

con.close()
