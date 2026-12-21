#!/usr/bin/env python3
"""EXP-0056 Stage 4B prerequisite: causal 1-second source-0 trade-flow features.

Streams the single October ZIP member through DuckDB after disk extraction. RPI
(source=1) is excluded. The output is a complete UTC-second grid so zero-trade
seconds are explicit; the rolling 5-minute feature uses only seconds strictly
before the current second. No book prices or forward outcomes are read.
"""
from __future__ import annotations
import json, os, tempfile, zipfile
from pathlib import Path
import duckdb
from huggingface_hub import hf_hub_download

REPO = "ndeda/btc-okx-market-data"
ARCHIVE = "raw/okx/trades/2026/10/BTC-USDT-SWAP-trades-2026-10.zip"
START = 1790812800
SECONDS = 31 * 86400
OUT = Path("research-output/exp0056-stage4b-flow")
OUT_FILE = OUT / "source0_flow_1s.parquet"

def main():
    token = os.getenv("HF_TOKEN")
    if not token:
        raise RuntimeError("Missing HF_TOKEN")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="exp0056-flow-") as td:
        archive = hf_hub_download(repo_id=REPO, repo_type="dataset",
                                  filename=ARCHIVE, token=token, cache_dir=td)
        with zipfile.ZipFile(archive) as zf:
            members = [m for m in zf.infolist() if not m.is_dir()]
            if len(members) != 1:
                raise RuntimeError(f"Expected one monthly CSV member, found {len(members)}")
            member = members[0]
            if member.file_size < 1_000_000_000:
                raise RuntimeError(f"Unexpectedly small trade member: {member.file_size}")
            csv_path = Path(td) / "october_trades.csv"
            with zf.open(member) as src, csv_path.open("wb") as dst:
                while True:
                    chunk = src.read(16 * 1024 * 1024)
                    if not chunk:
                        break
                    dst.write(chunk)
        db = duckdb.connect()
        db.execute("SET memory_limit='5GB'")
        db.execute("SET threads=2")
        db.execute("SET preserve_insertion_order=false")
        p = str(csv_path).replace("'", "''")
        parquet = str(OUT_FILE).replace("'", "''")
        sql = f"""
        COPY (
          WITH raw AS (
            SELECT CAST(FLOOR(CAST(created_time AS BIGINT)/1000.0) AS BIGINT) AS sec,
                   lower(side) AS side, CAST(size AS DOUBLE) AS qty
            FROM read_csv('{p}', header=true, auto_detect=false,
                 columns={{'instrument_name':'VARCHAR','trade_id':'BIGINT',
                          'side':'VARCHAR','price':'DOUBLE','size':'DOUBLE',
                          'created_time':'BIGINT','source':'VARCHAR'}},
                 delim=',', quote='"', escape='"', nullstr='')
            WHERE source='0'
              AND created_time >= {START * 1000}
              AND created_time < {(START + SECONDS) * 1000}
              AND side IN ('buy','sell') AND size > 0
          ), by_sec AS (
            SELECT sec,
                   sum(CASE WHEN side='buy' THEN qty ELSE 0 END) buy_qty,
                   sum(CASE WHEN side='sell' THEN qty ELSE 0 END) sell_qty,
                   count(*) trade_count
            FROM raw GROUP BY sec
          ), grid AS (
            SELECT {START} + i AS sec FROM range({SECONDS}) t(i)
          ), dense AS (
            SELECT g.sec, coalesce(b.buy_qty,0) buy_qty,
                   coalesce(b.sell_qty,0) sell_qty,
                   coalesce(b.trade_count,0) trade_count
            FROM grid g LEFT JOIN by_sec b USING(sec)
          ), rolling AS (
            SELECT *,
              sum(buy_qty) OVER (ORDER BY sec RANGE BETWEEN 300 PRECEDING AND 1 PRECEDING) buy_qty_prev300,
              sum(sell_qty) OVER (ORDER BY sec RANGE BETWEEN 300 PRECEDING AND 1 PRECEDING) sell_qty_prev300,
              sum(trade_count) OVER (ORDER BY sec RANGE BETWEEN 300 PRECEDING AND 1 PRECEDING) trades_prev300
            FROM dense
          )
          SELECT sec, buy_qty, sell_qty, trade_count,
                 buy_qty_prev300, sell_qty_prev300, trades_prev300,
                 CASE WHEN buy_qty_prev300 + sell_qty_prev300 > 0
                      THEN (buy_qty_prev300-sell_qty_prev300)/
                           (buy_qty_prev300+sell_qty_prev300)
                      ELSE NULL END AS source0_imbalance_prev300
          FROM rolling ORDER BY sec
        ) TO '{parquet}' (FORMAT PARQUET, COMPRESSION ZSTD)
        """
        db.execute(sql)
        n = db.execute(f"SELECT count(*) FROM read_parquet('{parquet}')").fetchone()[0]
        bounds = db.execute(
            f"SELECT min(sec),max(sec),sum(trade_count),sum(CASE WHEN trades_prev300=0 THEN 1 ELSE 0 END) "
            f"FROM read_parquet('{parquet}')").fetchone()
        if n != SECONDS or bounds[0] != START or bounds[1] != START + SECONDS - 1:
            raise RuntimeError(f"Flow grid integrity failed: rows={n}, bounds={bounds[:2]}")
        metadata = {
            "experiment": "EXP-0056 Stage 4B source-0 flow prerequisite",
            "source_archive": ARCHIVE,
            "member": member.filename,
            "uncompressed_bytes": member.file_size,
            "grid_seconds": int(n),
            "start_sec": int(bounds[0]),
            "end_sec": int(bounds[1]),
            "source0_trade_count": int(bounds[2] or 0),
            "seconds_with_no_source0_trades_in_prior_300s": int(bounds[3] or 0),
            "feature": "source0 signed aggressor quantity imbalance over prior 300 UTC seconds, excluding current second",
            "zero_trade_seconds": "explicitly represented as zero quantities",
            "source1_rpi": "excluded",
            "forward_outcomes_read": False,
            "limitations": ["This is a covariate build only; no wall outcomes or matching performed.",
                            "A null imbalance means no source-0 volume in the preceding 300 seconds."]
        }
        (OUT / "metadata.json").write_text(json.dumps(metadata, indent=2))
        print(json.dumps(metadata, indent=2), flush=True)

if __name__ == "__main__":
    main()
