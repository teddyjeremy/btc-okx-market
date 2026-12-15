#!/usr/bin/env python3
"""EXP-0023 stage 1: parallel raw-trade aggregation with DuckDB.

Produces compact minute x exact-price x source aggregates. This is a durable,
reusable intermediate; profile calculations and event studies are separate stages.
"""
from __future__ import annotations
import json, os, zipfile
from pathlib import Path
import duckdb
from huggingface_hub import hf_hub_download

REPO = "ndeda/btc-okx-market-data"
ARCHIVE = "raw/okx/trades/2026/10/BTC-USDT-SWAP-trades-2026-10.zip"
OUT = Path("research-output/exp0023-aggregates")
START_MS = 1790812800000  # 2026-10-01 00:00 UTC
END_MS = 1793491200000    # 2026-11-01 00:00 UTC

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    archive = hf_hub_download(repo_id=REPO, repo_type="dataset", filename=ARCHIVE,
                              cache_dir="hf-cache", token=os.getenv("HF_TOKEN") or None)
    extracted = Path("work/trades.csv")
    extracted.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        members = [n for n in z.namelist() if n.lower().endswith(".csv")]
        if len(members) != 1:
            raise RuntimeError(f"Expected one CSV member, found {members}")
        member = members[0]
        with z.open(member) as src, extracted.open("wb") as dst:
            import shutil
            shutil.copyfileobj(src, dst, length=8 * 1024 * 1024)
        uncompressed_bytes = z.getinfo(member).file_size

    db = duckdb.connect("work/exp0023.duckdb")
    db.execute("SET threads TO 2")
    db.execute("SET memory_limit='6GB'")
    db.execute("SET preserve_insertion_order=false")
    csv_path = str(extracted.resolve()).replace("'", "''")
    db.execute(f"""
      CREATE OR REPLACE VIEW trades AS
      SELECT instrument_name, trade_id, lower(side) AS side,
             CAST(price AS DOUBLE) AS price,
             CAST(size AS DOUBLE) AS size,
             CAST(created_time AS BIGINT) AS ts_ms,
             CAST(source AS VARCHAR) AS source
      FROM read_csv('{csv_path}', header=true, auto_detect=false,
        columns={{'instrument_name':'VARCHAR','trade_id':'VARCHAR','side':'VARCHAR',
                 'price':'DOUBLE','size':'DOUBLE','created_time':'BIGINT','source':'VARCHAR'}},
        parallel=true, ignore_errors=false)
    """)
    totals = db.execute(f"""
      SELECT count(*) AS archive_rows,
        count(*) FILTER (WHERE ts_ms < {START_MS}) AS pre_window_rows,
        count(*) FILTER (WHERE ts_ms >= {START_MS} AND ts_ms < {END_MS}) AS october_rows,
        count(*) FILTER (WHERE ts_ms >= {END_MS}) AS post_window_rows,
        min(ts_ms) AS first_trade_ms, max(ts_ms) AS last_trade_ms,
        count(*) FILTER (WHERE instrument_name <> 'BTC-USDT-SWAP') AS other_instruments,
        count(*) FILTER (WHERE price <= 0 OR size <= 0) AS invalid_price_size
      FROM trades
    """).fetchdf().iloc[0].to_dict()
    output = str((OUT / "minute_price_source_aggregates.parquet").resolve()).replace("'", "''")
    db.execute(f"""
      COPY (
        SELECT (ts_ms // 60000) * 60000 AS minute_ms,
               price, source,
               count(*)::BIGINT AS trade_count,
               sum(size)::DOUBLE AS qty_native,
               sum(CASE WHEN side='buy' THEN size ELSE 0 END)::DOUBLE AS buy_qty_native,
               sum(CASE WHEN side='sell' THEN size ELSE 0 END)::DOUBLE AS sell_qty_native
        FROM trades
        WHERE instrument_name='BTC-USDT-SWAP'
          AND ts_ms < {END_MS} AND price > 0 AND size > 0
          AND source IN ('0','1')
        GROUP BY 1,2,3
        ORDER BY 1,2,3
      ) TO '{output}' (FORMAT PARQUET, COMPRESSION ZSTD)
    """)
    agg = db.execute(f"SELECT count(*) AS aggregate_rows, sum(trade_count) AS represented_trades, min(minute_ms) AS first_minute_ms, max(minute_ms) AS last_minute_ms FROM read_parquet('{output}')").fetchdf().iloc[0].to_dict()
    metadata = {
      "experiment":"EXP-0023 stage 1 raw trade aggregation",
      "source_archive":ARCHIVE,"archive_member":member,
      "archive_uncompressed_bytes":uncompressed_bytes,
      "aggregation_key":["minute_ms","exact observed price","source"],
      "source_0":"normal public trades","source_1":"RPI; retained separately",
      "quantity_units":"native exchange quantity units; no BTC/USD conversion assumed",
      "time_rule":"exchange created_time Unix milliseconds; includes pre-window context and excludes timestamps at/after 2026-11-01 UTC",
      "engine":"DuckDB parallel CSV scan and GROUP BY; two threads; 6GB memory limit",
      "totals":totals,"aggregates":agg,
      "next_stage":"Build rolling 1h/4h/24h and UTC-session profiles from this compact aggregate. Do not rescan raw CSV."
    }
    (OUT/"aggregation_metadata.json").write_text(json.dumps(metadata,indent=2,default=str))
    print(json.dumps(metadata,indent=2,default=str),flush=True)
    db.close()

if __name__=="__main__":
    main()
