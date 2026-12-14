from __future__ import annotations
import csv, gzip, json, os, shutil, tempfile, zipfile
from pathlib import Path
from datetime import datetime, timezone
import duckdb
import numpy as np
import pandas as pd
from huggingface_hub import hf_hub_download
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HF_REPO = "ndeda/btc-okx-market-data"
START_MS = 1790812800000
END_MS = 1793491200000
ROOT = Path("research-output/q3-price-acceleration")
BOOK_DIR = ROOT / "book_seconds"
ROOT.mkdir(parents=True, exist_ok=True)
BOOK_DIR.mkdir(parents=True, exist_ok=True)
DB = duckdb.connect(str(ROOT / "q3.duckdb"))
DB.execute("SET memory_limit='5GB'")
DB.execute("SET threads=2")
TMP = ROOT / "duckdb_tmp"
TMP.mkdir(exist_ok=True)
DB.execute(f"SET temp_directory='{TMP.resolve()}'")

def hf_download(rel, cache):
    return Path(hf_hub_download(repo_id=HF_REPO, repo_type="dataset",
        filename=rel, cache_dir=str(cache), token=os.getenv("HF_TOKEN") or None))

def process_book_day(day):
    rel=f"raw/okx/orderbook_50/2026/10/BTC-USDT-SWAP.OK-2026-10-{day:02d}.csv.gz"
    cache=Path(tempfile.mkdtemp(prefix=f"q3-book-{day:02d}-"))
    try:
        path=hf_download(rel,cache)
        with gzip.open(path,"rt",encoding="utf-8-sig",newline="") as f:
            header=next(csv.reader(f))
        cols={}
        for name in header:
            if name in ("timeMs","exchTimeMs"): cols[name]="BIGINT"
            elif name.endswith("_px") or name.endswith("_qty"): cols[name]="DOUBLE"
            elif name.endswith("_ordCnt"): cols[name]="BIGINT"
            else: cols[name]="VARCHAR"
        col_sql="{"+", ".join("'"+k.replace("'","''")+"': '"+v+"'" for k,v in cols.items())+"}"
        expr=[
          "exchTimeMs",
          "CAST(FLOOR(exchTimeMs/1000.0) AS BIGINT) AS sec",
          "((bid_1_px+ask_1_px)/2.0) AS mid",
          "((ask_1_px-bid_1_px)/NULLIF((ask_1_px+bid_1_px)/2.0,0)*10000.0) AS spread_bps",
          "((ask_1_px*bid_1_qty+bid_1_px*ask_1_qty)/NULLIF(bid_1_qty+ask_1_qty,0)) AS microprice"
        ]
        retained_features = ["microprice"]
        for n in (1, 5, 10, 20, 50):
            bid=" + ".join(f"bid_{i}_qty" for i in range(1,n+1))
            ask=" + ".join(f"ask_{i}_qty" for i in range(1,n+1))
            bid_orders=" + ".join(f"bid_{i}_ordCnt" for i in range(1,n+1))
            ask_orders=" + ".join(f"ask_{i}_ordCnt" for i in range(1,n+1))
            expr += [f"({bid}) AS bid_depth_{n}", f"({ask}) AS ask_depth_{n}",
                     f"({bid_orders}) AS bid_order_count_{n}", f"({ask_orders}) AS ask_order_count_{n}"]
            retained_features += [f"bid_depth_{n}", f"ask_depth_{n}",
                                  f"bid_order_count_{n}", f"ask_order_count_{n}"]
        mid_expr="((bid_1_px+ask_1_px)/2.0)"
        for band in (1, 2, 5, 10):
            bid_band=" + ".join(f"CASE WHEN bid_{i}_px >= {mid_expr}*(1-{band}/10000.0) THEN bid_{i}_qty ELSE 0 END" for i in range(1,51))
            ask_band=" + ".join(f"CASE WHEN ask_{i}_px <= {mid_expr}*(1+{band}/10000.0) THEN ask_{i}_qty ELSE 0 END" for i in range(1,51))
            expr += [f"({bid_band}) AS bid_depth_{band}bps", f"({ask_band}) AS ask_depth_{band}bps"]
            retained_features += [f"bid_depth_{band}bps", f"ask_depth_{band}bps"]
        agg_features=",\n              ".join(f"arg_max({name},exchTimeMs) {name}" for name in retained_features)
        out=(BOOK_DIR/f"2026-10-{day:02d}.parquet").resolve()
        DB.execute(f"""
          COPY (
            WITH src AS (SELECT {", ".join(expr)}
              FROM read_csv('{str(path).replace("'","''")}',header=true,auto_detect=false,
                columns={col_sql},delim=',',quote='"',escape='"',nullstr='')),
            filtered AS (SELECT * FROM src WHERE exchTimeMs >= {START_MS} AND exchTimeMs < {END_MS}
                AND mid>0 AND spread_bps>=0)
            SELECT sec, arg_max(exchTimeMs,exchTimeMs) exchTimeMs,
              arg_max(mid,exchTimeMs) mid, arg_max(spread_bps,exchTimeMs) spread_bps,
              {agg_features}
            FROM filtered GROUP BY sec ORDER BY sec
          ) TO '{out}' (FORMAT PARQUET,COMPRESSION ZSTD)
        """)
        rows=DB.execute("SELECT COUNT(*) FROM read_parquet(?)",[str(out)]).fetchone()[0]
        print(f"BOOK_DAY_DONE day={day} rows={rows}",flush=True)
    finally:
        shutil.rmtree(cache,ignore_errors=True)

def process_trades():
    rel="raw/okx/trades/2026/10/BTC-USDT-SWAP-trades-2026-10.zip"
    cache=Path(tempfile.mkdtemp(prefix="q3-trades-"))
    extracted=ROOT/"trades.csv"
    try:
        archive=hf_download(rel,cache)
        with zipfile.ZipFile(archive) as zf:
            members=[n for n in zf.namelist() if n.lower().endswith(".csv")]
            if len(members)!=1: raise RuntimeError(f"Expected one CSV, got {members}")
            with zf.open(members[0]) as src, extracted.open("wb") as dst:
                shutil.copyfileobj(src,dst,8*1024*1024)
        out=(ROOT/"trade_seconds.parquet").resolve()
        DB.execute(f"""
          COPY (
            SELECT CAST(FLOOR(CAST(created_time AS BIGINT)/1000.0) AS BIGINT) sec,
              COUNT(*)::BIGINT trade_count,
              SUM(CASE WHEN lower(side)='buy' THEN CAST(size AS DOUBLE) ELSE 0 END) buy_contracts,
              SUM(CASE WHEN lower(side)='sell' THEN CAST(size AS DOUBLE) ELSE 0 END) sell_contracts
            FROM read_csv('{str(extracted.resolve())}',header=true,auto_detect=false,
              columns={{'instrument_name':'VARCHAR','trade_id':'VARCHAR','side':'VARCHAR',
                'price':'DOUBLE','size':'DOUBLE','created_time':'BIGINT','source':'VARCHAR'}},
              delim=',',quote='"',escape='"',nullstr='')
            WHERE created_time >= {START_MS} AND created_time < {END_MS}
              AND lower(side) IN ('buy','sell')
            GROUP BY sec ORDER BY sec
          ) TO '{out}' (FORMAT PARQUET,COMPRESSION ZSTD)
        """)
        print("TRADES_DONE",flush=True)
    finally:
        extracted.unlink(missing_ok=True)
        shutil.rmtree(cache,ignore_errors=True)

def safe(v):
    if pd.isna(v): return None
    if isinstance(v,(np.integer,)): return int(v)
    if isinstance(v,(np.floating,float)): return float(v)
    return v

def main():
    for day in range(1,32): process_book_day(day)
    process_trades()
    book_glob=str((BOOK_DIR/"*.parquet").resolve()).replace("'","''")
    trade_path=str((ROOT/"trade_seconds.parquet").resolve()).replace("'","''")
    joined=(ROOT/"q3_joined.parquet").resolve()
    # Use every observed book second through the final observed trade second. Empty trade
    # seconds inside the covered archive window are explicitly represented as zero flow.
    DB.execute(f"""
      COPY (
        WITH b AS (
          SELECT * FROM read_parquet('{book_glob}')
        ),
        t AS (SELECT * FROM read_parquet('{trade_path}')),
        last_trade AS (SELECT MAX(sec) last_sec FROM t),
        base AS (
          SELECT b.* EXCLUDE (exchTimeMs),
            COALESCE(t.trade_count,0) trade_count,
            COALESCE(t.buy_contracts,0.0) buy_contracts,
            COALESCE(t.sell_contracts,0.0) sell_contracts,
            COALESCE(t.buy_contracts,0.0)-COALESCE(t.sell_contracts,0.0) signed_flow,
            COALESCE(t.buy_contracts,0.0)+COALESCE(t.sell_contracts,0.0) total_flow
          FROM b CROSS JOIN last_trade l LEFT JOIN t USING(sec)
          WHERE b.sec <= l.last_sec
        ),
        lagged AS (
          SELECT *,
            LAG(sec,1) OVER(ORDER BY sec) sec_m1,
            LAG(sec,2) OVER(ORDER BY sec) sec_m2,
            LAG(sec,5) OVER(ORDER BY sec) sec_m5,
            LAG(sec,30) OVER(ORDER BY sec) sec_m30,
            LAG(sec,60) OVER(ORDER BY sec) sec_m60,
            LAG(sec,300) OVER(ORDER BY sec) sec_m300,
            LAG(signed_flow,1) OVER(ORDER BY sec) flow_m1,
            LAG(signed_flow,2) OVER(ORDER BY sec) flow_m2,
            LAG(bid_depth_10,1) OVER(ORDER BY sec) bid_depth_10_m1,
            LAG(ask_depth_10,1) OVER(ORDER BY sec) ask_depth_10_m1,
            LAG(bid_depth_10,5) OVER(ORDER BY sec) bid_depth_10_m5,
            LAG(ask_depth_10,5) OVER(ORDER BY sec) ask_depth_10_m5,
            LAG(bid_depth_10,30) OVER(ORDER BY sec) bid_depth_10_m30,
            LAG(ask_depth_10,30) OVER(ORDER BY sec) ask_depth_10_m30,
            LAG(bid_depth_10,60) OVER(ORDER BY sec) bid_depth_10_m60,
            LAG(ask_depth_10,60) OVER(ORDER BY sec) ask_depth_10_m60,
            LAG(bid_depth_10,300) OVER(ORDER BY sec) bid_depth_10_m300,
            LAG(ask_depth_10,300) OVER(ORDER BY sec) ask_depth_10_m300,
            LEAD(sec,1) OVER(ORDER BY sec) sec_p1,
            LEAD(sec,2) OVER(ORDER BY sec) sec_p2,
            LEAD(sec,5) OVER(ORDER BY sec) sec_p5,
            LEAD(sec,10) OVER(ORDER BY sec) sec_p10,
            LEAD(mid,1) OVER(ORDER BY sec) mid_p1,
            LEAD(mid,2) OVER(ORDER BY sec) mid_p2,
            LEAD(mid,5) OVER(ORDER BY sec) mid_p5,
            LEAD(mid,10) OVER(ORDER BY sec) mid_p10
          FROM base
        ),
        features AS (
          SELECT *,
            signed_flow/NULLIF(total_flow,0) flow_imbalance,
            CASE WHEN sec_m1=sec-1 THEN (bid_depth_10-bid_depth_10_m1)/NULLIF(bid_depth_10_m1,0) END bid_depth_10_change_1s,
            CASE WHEN sec_m1=sec-1 THEN (ask_depth_10-ask_depth_10_m1)/NULLIF(ask_depth_10_m1,0) END ask_depth_10_change_1s,
            CASE WHEN sec_m5=sec-5 THEN (bid_depth_10-bid_depth_10_m5)/NULLIF(bid_depth_10_m5,0) END bid_depth_10_change_5s,
            CASE WHEN sec_m5=sec-5 THEN (ask_depth_10-ask_depth_10_m5)/NULLIF(ask_depth_10_m5,0) END ask_depth_10_change_5s,
            CASE WHEN sec_m30=sec-30 THEN (bid_depth_10-bid_depth_10_m30)/NULLIF(bid_depth_10_m30,0) END bid_depth_10_change_30s,
            CASE WHEN sec_m30=sec-30 THEN (ask_depth_10-ask_depth_10_m30)/NULLIF(ask_depth_10_m30,0) END ask_depth_10_change_30s,
            CASE WHEN sec_m60=sec-60 THEN (bid_depth_10-bid_depth_10_m60)/NULLIF(bid_depth_10_m60,0) END bid_depth_10_change_60s,
            CASE WHEN sec_m60=sec-60 THEN (ask_depth_10-ask_depth_10_m60)/NULLIF(ask_depth_10_m60,0) END ask_depth_10_change_60s,
            CASE WHEN sec_m300=sec-300 THEN (bid_depth_10-bid_depth_10_m300)/NULLIF(bid_depth_10_m300,0) END bid_depth_10_change_300s,
            CASE WHEN sec_m300=sec-300 THEN (ask_depth_10-ask_depth_10_m300)/NULLIF(ask_depth_10_m300,0) END ask_depth_10_change_300s,
            CASE WHEN sec_m1=sec-1 THEN (bid_depth_10-ask_depth_10)/NULLIF(bid_depth_10+ask_depth_10,0) - (bid_depth_10_m1-ask_depth_10_m1)/NULLIF(bid_depth_10_m1+ask_depth_10_m1,0) END book_imbalance_10_change_1s,
            CASE WHEN sec_m5=sec-5 THEN (bid_depth_10-ask_depth_10)/NULLIF(bid_depth_10+ask_depth_10,0) - (bid_depth_10_m5-ask_depth_10_m5)/NULLIF(bid_depth_10_m5+ask_depth_10_m5,0) END book_imbalance_10_change_5s,
            (bid_depth_1-ask_depth_1)/NULLIF(bid_depth_1+ask_depth_1,0) book_imbalance_1,
            (bid_depth_5-ask_depth_5)/NULLIF(bid_depth_5+ask_depth_5,0) book_imbalance_5,
            (bid_depth_10-ask_depth_10)/NULLIF(bid_depth_10+ask_depth_10,0) book_imbalance_10,
            (bid_depth_20-ask_depth_20)/NULLIF(bid_depth_20+ask_depth_20,0) book_imbalance_20,
            (bid_depth_50-ask_depth_50)/NULLIF(bid_depth_50+ask_depth_50,0) book_imbalance_50,
            (bid_depth_1bps-ask_depth_1bps)/NULLIF(bid_depth_1bps+ask_depth_1bps,0) book_imbalance_1bps,
            (bid_depth_2bps-ask_depth_2bps)/NULLIF(bid_depth_2bps+ask_depth_2bps,0) book_imbalance_2bps,
            (bid_depth_5bps-ask_depth_5bps)/NULLIF(bid_depth_5bps+ask_depth_5bps,0) book_imbalance_5bps,
            (bid_depth_10bps-ask_depth_10bps)/NULLIF(bid_depth_10bps+ask_depth_10bps,0) book_imbalance_10bps,
            (microprice/mid-1.0)*10000.0 microprice_basis_bps,
            CASE WHEN signed_flow>0 THEN ask_depth_5 ELSE bid_depth_5 END opposing_depth_5,
            ABS(signed_flow)/NULLIF(CASE WHEN signed_flow>0 THEN ask_depth_5 ELSE bid_depth_5 END,0) pressure_ratio,
            CASE WHEN signed_flow<>0 AND sec_m1=sec-1 AND sec_m2=sec-2
              AND SIGN(signed_flow)=SIGN(flow_m1) AND SIGN(signed_flow)=SIGN(flow_m2)
              THEN 1 ELSE 0 END persistent_3s,
            CASE WHEN signed_flow<>0 AND sec_m1=sec-1 AND sec_m2=sec-2
              AND SIGN(signed_flow)=SIGN(flow_m1) AND SIGN(signed_flow)=SIGN(flow_m2)
              AND ABS(signed_flow)>ABS(flow_m1) AND ABS(flow_m1)>ABS(flow_m2)
              THEN 1 ELSE 0 END escalating_3s
          FROM lagged
        ),
        outcomes AS (
          SELECT *,
            CASE WHEN sec_p1=sec+1 THEN (LN(mid_p1/mid))*10000.0 END ret_0_1_bps,
            CASE WHEN sec_p1=sec+1 AND sec_p2=sec+2 THEN (LN(mid_p2/mid_p1))*10000.0 END ret_1_2_bps,
            CASE WHEN sec_p5=sec+5 THEN (LN(mid_p5/mid))*10000.0 END ret_0_5_bps,
            CASE WHEN sec_p5=sec+5 AND sec_p10=sec+10 THEN (LN(mid_p10/mid_p5))*10000.0 END ret_5_10_bps,
            CASE WHEN sec_p1=sec+1 AND sec_p2=sec+2
              THEN ((LN(mid_p2/mid_p1)-LN(mid_p1/mid))*10000.0) END accel_1s_bps,
            CASE WHEN sec_p5=sec+5 AND sec_p10=sec+10
              THEN ((LN(mid_p10/mid_p5)-LN(mid_p5/mid))*10000.0) END accel_5s_bps
          FROM features
        )
        SELECT *,
          CASE WHEN signed_flow=0 THEN 'no_directional_flow'
            WHEN escalating_3s=1 THEN 'persistent_escalating'
            WHEN persistent_3s=1 THEN 'persistent_not_escalating'
            ELSE 'isolated_or_interrupted' END flow_state,
          CASE WHEN signed_flow<>0 THEN SIGN(signed_flow)*ret_0_1_bps END directional_ret_1s_bps,
          CASE WHEN signed_flow<>0 THEN SIGN(signed_flow)*ret_0_5_bps END directional_ret_5s_bps,
          CASE WHEN signed_flow<>0 THEN SIGN(signed_flow)*ret_5_10_bps END directional_ret_5_10_bps,
          CASE WHEN signed_flow<>0 THEN SIGN(signed_flow)*accel_1s_bps END directional_accel_1s_bps,
          CASE WHEN signed_flow<>0 THEN SIGN(signed_flow)*accel_5s_bps END directional_accel_5s_bps
        FROM outcomes
      ) TO '{joined}' (FORMAT PARQUET,COMPRESSION ZSTD)
    """)
    jp=str(joined).replace("'","''")
    # Quantile buckets computed only among directional-flow observations with exact 10s outcomes.
    DB.execute(f"""
      COPY (
        WITH x AS (
          SELECT *, NTILE(5) OVER(ORDER BY ABS(signed_flow)) flow_size_q,
            NTILE(5) OVER(ORDER BY opposing_depth_5) depth_q,
            NTILE(5) OVER(ORDER BY pressure_ratio) pressure_q
          FROM read_parquet('{jp}')
          WHERE signed_flow<>0 AND accel_5s_bps IS NOT NULL AND pressure_ratio IS NOT NULL
        )
        SELECT * FROM x
      ) TO '{(ROOT/'q3_classified.parquet').resolve()}' (FORMAT PARQUET,COMPRESSION ZSTD)
    """)
    classified=str((ROOT/"q3_classified.parquet").resolve()).replace("'","''")
    state=DB.execute(f"""
      SELECT flow_state, COUNT(*) n,
        AVG(directional_ret_1s_bps) mean_directional_1s_bps,
        AVG(directional_ret_5s_bps) mean_directional_0_5s_bps,
        AVG(directional_ret_5_10_bps) mean_directional_5_10s_bps,
        AVG(ABS(ret_0_5_bps)) mean_abs_0_5s_move_bps,
        AVG(directional_accel_1s_bps) mean_directional_accel_1s_bps,
        AVG(directional_accel_5s_bps) mean_directional_accel_5s_bps,
        AVG(CASE WHEN directional_accel_5s_bps>0 THEN 1.0 ELSE 0.0 END) pct_accelerating_5s,
        AVG(CASE WHEN directional_ret_5s_bps>0 THEN 1.0 ELSE 0.0 END) pct_moved_with_flow_0_5s,
        AVG(CASE WHEN directional_ret_5s_bps<0 THEN 1.0 ELSE 0.0 END) pct_moved_against_flow_0_5s,
        AVG(ABS(signed_flow)) mean_abs_flow_contracts,
        AVG(opposing_depth_5) mean_opposing_depth_contracts,
        AVG(pressure_ratio) mean_flow_to_depth_ratio
      FROM read_parquet('{jp}')
      WHERE signed_flow<>0 AND accel_5s_bps IS NOT NULL
      GROUP BY flow_state ORDER BY CASE flow_state
        WHEN 'isolated_or_interrupted' THEN 1 WHEN 'persistent_not_escalating' THEN 2
        WHEN 'persistent_escalating' THEN 3 ELSE 4 END
    """).fetchdf()
    state.to_csv(ROOT/"flow_persistence_response.csv",index=False)
    pressure=DB.execute(f"""
      SELECT pressure_q, COUNT(*) n,
        AVG(pressure_ratio) mean_flow_to_depth_ratio,
        AVG(directional_ret_5s_bps) mean_directional_0_5s_bps,
        AVG(directional_ret_5_10_bps) mean_directional_5_10s_bps,
        AVG(directional_accel_5s_bps) mean_directional_accel_5s_bps,
        AVG(CASE WHEN directional_accel_5s_bps>0 THEN 1.0 ELSE 0.0 END) pct_accelerating_5s,
        AVG(CASE WHEN directional_ret_5s_bps<0 THEN 1.0 ELSE 0.0 END) pct_moved_against_flow_0_5s,
        AVG(opposing_depth_5) mean_opposing_depth_contracts,
        AVG(ABS(signed_flow)) mean_abs_flow_contracts
      FROM read_parquet('{classified}') GROUP BY pressure_q ORDER BY pressure_q
    """).fetchdf()
    pressure.to_csv(ROOT/"pressure_quintiles.csv",index=False)
    depth=DB.execute(f"""
      SELECT flow_size_q, depth_q, COUNT(*) n,
        AVG(ABS(signed_flow)) mean_abs_flow_contracts,
        AVG(opposing_depth_5) mean_opposing_depth_contracts,
        AVG(directional_ret_5s_bps) mean_directional_0_5s_bps,
        AVG(directional_accel_5s_bps) mean_directional_accel_5s_bps,
        AVG(CASE WHEN directional_accel_5s_bps>0 THEN 1.0 ELSE 0.0 END) pct_accelerating_5s
      FROM read_parquet('{classified}')
      GROUP BY flow_size_q,depth_q ORDER BY flow_size_q,depth_q
    """).fetchdf()
    depth.to_csv(ROOT/"depth_by_flow_size.csv",index=False)
    daily=DB.execute(f"""
      SELECT CAST(TO_TIMESTAMP(sec) AS DATE) utc_date,flow_state,COUNT(*) n,
        AVG(directional_accel_5s_bps) mean_directional_accel_5s_bps,
        AVG(CASE WHEN directional_ret_5s_bps>0 THEN 1.0 ELSE 0.0 END) pct_moved_with_flow_5s,
        AVG(CASE WHEN directional_accel_5s_bps>0 THEN 1.0 ELSE 0.0 END) pct_accelerating_5s
      FROM read_parquet('{jp}')
      WHERE signed_flow<>0 AND accel_5s_bps IS NOT NULL
      GROUP BY utc_date,flow_state ORDER BY utc_date,flow_state
    """).fetchdf()
    daily.to_csv(ROOT/"daily_flow_state.csv",index=False)
    # Paired UTC-day bootstrap: accelerating-persistence minus isolated/interrupted flow.
    pivot=daily.pivot(index="utc_date",columns="flow_state",values="mean_directional_accel_5s_bps")
    if "persistent_escalating" in pivot and "isolated_or_interrupted" in pivot:
        # Exclude the partial final date; use only complete Oct 1-30 dates.
        paired=pivot.dropna(subset=["persistent_escalating","isolated_or_interrupted"])
        paired=paired[paired.index.astype(str)<"2026-10-31"]
        diffs=(paired["persistent_escalating"]-paired["isolated_or_interrupted"]).to_numpy()
    else: diffs=np.array([])
    boot_ci=None
    if len(diffs)>=5:
        rng=np.random.default_rng(20261031)
        boot=np.array([rng.choice(diffs,size=len(diffs),replace=True).mean() for _ in range(10000)])
        boot_ci=[float(np.quantile(boot,.025)),float(np.quantile(boot,.975))]
    # Overall coverage and data diagnostics.
    cov=DB.execute(f"""
      SELECT COUNT(*) n_book_seconds,MIN(sec) first_sec,MAX(sec) last_sec,
        SUM(CASE WHEN trade_count>0 THEN 1 ELSE 0 END) trade_active_seconds,
        SUM(CASE WHEN sec_p1=sec+1 THEN 1 ELSE 0 END) contiguous_next_second
      FROM (SELECT *,LEAD(sec) OVER(ORDER BY sec) sec_p1 FROM read_parquet('{jp}'))
    """).fetchdf().iloc[0].to_dict()
    corr=DB.execute(f"""
      SELECT CORR(ABS(signed_flow),ABS(ret_0_1_bps)) corr_abs_flow_abs_next1,
        CORR(pressure_ratio,ABS(ret_0_5_bps)) corr_pressure_abs_move5,
        CORR(pressure_ratio,directional_accel_5s_bps) corr_pressure_accel5,
        COUNT(*) n
      FROM read_parquet('{jp}')
      WHERE signed_flow<>0 AND accel_5s_bps IS NOT NULL AND pressure_ratio IS NOT NULL
    """).fetchdf().iloc[0].to_dict()
    result={
      "question":"When does buying or selling pressure accelerate price?",
      "instrument":"OKX BTC-USDT-SWAP",
      "research_window_utc":{"start":"2026-10-01T00:00:00Z","trade_coverage_end":"2026-10-31T15:59:59.878Z","scheduled_end_exclusive":"2026-11-01T00:00:00Z"},
      "generated_at_utc":datetime.now(timezone.utc).isoformat(),
      "definitions":{
        "persistent_3s":"The current second and previous two consecutive seconds all have non-zero signed taker flow in the same direction.",
        "persistent_escalating":"Three consecutive same-direction seconds, with absolute signed contract flow increasing in each successive second.",
        "directional_acceleration_5s":"Flow-direction-adjusted return in seconds 5-10 after the observation minus flow-direction-adjusted return in seconds 0-5. Positive means the second five-second block moved more in the flow direction than the first; negative means it slowed or moved more against flow.",
        "flow_to_depth_ratio":"Absolute signed contract flow divided by displayed top-five depth on the opposing side (asks for buyer flow, bids for seller flow). It is a dimensionless snapshot ratio, not a fill probability."
      },
      "coverage":{k:safe(v) for k,v in cov.items()},
      "correlations":{k:safe(v) for k,v in corr.items()},
      "persistence_vs_isolated_daily_bootstrap":{
        "paired_complete_days":int(len(diffs)),
        "mean_daily_difference_accelerating_minus_isolated_bps":float(np.mean(diffs)) if len(diffs) else None,
        "bootstrap_95pct_interval":boot_ci,
        "resamples":10000,
        "method":"Paired resampling of complete UTC-day mean differences; October 31 excluded because trade coverage is partial. This is a day-level stability interval, not an event-level IID confidence interval."
      },
      "flow_persistence_groups":state.to_dict(orient="records"),
      "pressure_quintiles":pressure.to_dict(orient="records"),
      "limitations":[
        "October trade archive ends at 2026-10-31 15:59:59.878 UTC; final eight UTC hours are not represented.",
        "Trade sizes and book depth are OKX swap contracts; no unverified conversion to BTC or USD notional is made.",
        "A 1-second aggregation cannot resolve exact event order between individual trades and quote updates within that second.",
        "The book series uses the latest full 50-level row in each second, not a full event-by-event reconstruction.",
        "Flow-to-depth is a snapshot ratio and not an execution simulation; displayed orders can be cancelled or replenished.",
        "Associations are descriptive and do not prove that flow caused acceleration.",
        "The October sample is one month and one instrument; chronological out-of-sample validation is not included."
      ]
    }
    (ROOT/"summary_metrics.json").write_text(json.dumps(result,indent=2,default=str),encoding="utf-8")
    # Charts
    s=state[state.flow_state.isin(["isolated_or_interrupted","persistent_not_escalating","persistent_escalating"])]
    plt.figure(figsize=(9,5))
    plt.bar(s.flow_state,s.mean_directional_accel_5s_bps)
    plt.axhline(0,linewidth=.8)
    plt.ylabel("Mean directional acceleration (bps difference)")
    plt.title("Does persistent, increasing flow accelerate the next price move?")
    plt.xticks(rotation=12,ha="right");plt.grid(axis="y",alpha=.25);plt.tight_layout()
    plt.savefig(ROOT/"flow_persistence_acceleration.png",dpi=180);plt.close()
    plt.figure(figsize=(8,5))
    plt.plot(pressure.pressure_q,pressure.mean_directional_accel_5s_bps,marker="o")
    plt.axhline(0,linewidth=.8)
    plt.xlabel("Flow-to-opposing-depth quintile (1=lowest, 5=highest)")
    plt.ylabel("Mean directional acceleration (bps difference)")
    plt.title("Acceleration across aggressive-flow pressure quintiles")
    plt.grid(True,alpha=.25);plt.tight_layout()
    plt.savefig(ROOT/"pressure_quintile_acceleration.png",dpi=180);plt.close()
    pivot=depth.pivot(index="depth_q",columns="flow_size_q",values="mean_directional_accel_5s_bps")
    plt.figure(figsize=(8,5))
    for col in pivot.columns: plt.plot(pivot.index,pivot[col],marker="o",label=f"Flow size Q{col}")
    plt.axhline(0,linewidth=.8)
    plt.xlabel("Opposing-depth quintile (1=thinnest)")
    plt.ylabel("Mean directional acceleration (bps difference)")
    plt.title("Depth and acceleration, compared within flow-size groups")
    plt.legend();plt.grid(True,alpha=.25);plt.tight_layout()
    plt.savefig(ROOT/"depth_flow_acceleration.png",dpi=180);plt.close()
    print("Q3_SUMMARY",json.dumps(result,default=str),flush=True)
    print("Q3_FLOW_PERSISTENCE\n",state.to_string(index=False),flush=True)
    print("Q3_PRESSURE_QUINTILES\n",pressure.to_string(index=False),flush=True)
    print("Q3_DEPTH_BY_FLOW\n",depth.to_string(index=False),flush=True)
    print("Q3_ANALYSIS_COMPLETE",flush=True)

if __name__=="__main__": main()
