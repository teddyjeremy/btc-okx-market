from __future__ import annotations

import csv
import gzip
import json
import os
import shutil
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from huggingface_hub import hf_hub_download

HF_REPO = "ndeda/btc-okx-market-data"  # October 2026 raw archive source
START_MS = 1790812800000
END_MS = 1793491200000
ROOT = Path("research-output/q1-price-formation")
BOOK_DIR = ROOT / "book_seconds"
ROOT.mkdir(parents=True, exist_ok=True)
BOOK_DIR.mkdir(parents=True, exist_ok=True)
DB = duckdb.connect(str(ROOT / "analysis.duckdb"))
DB.execute("SET memory_limit='5GB'")
DB.execute("SET threads=2")
Path(ROOT / "duckdb_tmp").mkdir(exist_ok=True)
DB.execute(f"SET temp_directory='{(ROOT / 'duckdb_tmp').resolve()}'")

def hf_download(path: str, cache: Path) -> Path:
    return Path(hf_hub_download(repo_id=HF_REPO, repo_type="dataset",
                                filename=path, cache_dir=str(cache),
                                token=os.getenv("HF_TOKEN") or None))

def qident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'

def process_book_day(day: int) -> None:
    rel = f"raw/okx/orderbook_50/2026/10/BTC-USDT-SWAP.OK-2026-10-{day:02d}.csv.gz"
    cache = Path(tempfile.mkdtemp(prefix=f"hf-book-{day:02d}-"))
    try:
        path = hf_download(rel, cache)
        with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as stream:
            header = next(csv.reader(stream))
        selected = ["exchTimeMs"]
        for level in range(1, 51):
            for side in ("bid", "ask"):
                selected.extend([f"{side}_{level}_px", f"{side}_{level}_qty"])
        all_cols = {}
        for name in header:
            if name in ("timeMs", "exchTimeMs"):
                all_cols[name] = "BIGINT"
            elif name.endswith("_px") or name.endswith("_qty"):
                all_cols[name] = "DOUBLE"
            else:
                all_cols[name] = "VARCHAR"
        col_sql = "{" + ", ".join("'" + k.replace("'", "''") + "': '" + v + "'" for k, v in all_cols.items()) + "}"
        include_sql = "[" + ", ".join("'" + x + "'" for x in selected) + "]"
        expressions = [
            "exchTimeMs",
            "CAST(FLOOR(exchTimeMs / 1000.0) AS BIGINT) AS sec",
            "((bid_1_px + ask_1_px) / 2.0) AS mid",
            "(ask_1_px - bid_1_px) AS spread",
            "((ask_1_px - bid_1_px) / ((ask_1_px + bid_1_px) / 2.0) * 10000.0) AS spread_bps",
        ]
        for n in (1, 5, 10, 20, 50):
            bid = " + ".join(f"bid_{i}_qty" for i in range(1, n + 1))
            ask = " + ".join(f"ask_{i}_qty" for i in range(1, n + 1))
            expressions.extend([f"({bid}) AS bid_depth_{n}", f"({ask}) AS ask_depth_{n}"])
            expressions.append(f"(({bid}) - ({ask})) / NULLIF(({bid}) + ({ask}), 0) AS depth_imbalance_{n}")
        feature_sql = ",\n".join(expressions)
        output = (BOOK_DIR / f"2026-10-{day:02d}.parquet").resolve()
        sql = f"""
            COPY (
              WITH src AS (
                SELECT {feature_sql}
                FROM read_csv('{str(path).replace("'", "''")}',
                    header=true, auto_detect=false, columns={col_sql},
                    delim=',', quote='"', escape='"', nullstr='')
              ),
              per_second AS (
                SELECT sec,
                  arg_max(exchTimeMs, exchTimeMs) AS exchTimeMs,
                  arg_max(mid, exchTimeMs) AS mid,
                  arg_max(spread, exchTimeMs) AS spread,
                  arg_max(spread_bps, exchTimeMs) AS spread_bps,
                  {", ".join(f"arg_max(bid_depth_{n}, exchTimeMs) AS bid_depth_{n}, arg_max(ask_depth_{n}, exchTimeMs) AS ask_depth_{n}, arg_max(depth_imbalance_{n}, exchTimeMs) AS depth_imbalance_{n}" for n in (1,5,10,20,50))}
                FROM src
                WHERE exchTimeMs >= {START_MS} AND exchTimeMs < {END_MS}
                  AND mid > 0 AND spread >= 0
                GROUP BY sec
              )
              SELECT * FROM per_second ORDER BY sec
            ) TO '{str(output)}' (FORMAT PARQUET, COMPRESSION ZSTD)
        """
        DB.execute(sql)
        print(f"BOOK_DAY_DONE day={day:02d} output={output.stat().st_size}", flush=True)
    finally:
        shutil.rmtree(cache, ignore_errors=True)

def process_trades() -> None:
    rel = "raw/okx/trades/2026/10/BTC-USDT-SWAP-trades-2026-10.zip"
    cache = Path(tempfile.mkdtemp(prefix="hf-trades-"))
    extracted = ROOT / "trades-october.csv"
    try:
        archive = hf_download(rel, cache)
        with zipfile.ZipFile(archive) as zf:
            members = [n for n in zf.namelist() if n.lower().endswith(".csv")]
            if len(members) != 1:
                raise RuntimeError(f"Expected one trade CSV, found {members}")
            with zf.open(members[0]) as src, extracted.open("wb") as dst:
                shutil.copyfileobj(src, dst, length=8 * 1024 * 1024)
        out = (ROOT / "trade_seconds.parquet").resolve()
        DB.execute(f"""
          COPY (
            SELECT
              CAST(FLOOR(CAST(created_time AS BIGINT) / 1000.0) AS BIGINT) AS sec,
              COUNT(*)::BIGINT AS trade_count,
              SUM(CASE WHEN lower(side)='buy' THEN CAST(size AS DOUBLE) ELSE 0 END) AS buy_contracts,
              SUM(CASE WHEN lower(side)='sell' THEN CAST(size AS DOUBLE) ELSE 0 END) AS sell_contracts,
              SUM(CASE WHEN lower(side)='buy' THEN CAST(size AS DOUBLE)*CAST(price AS DOUBLE) ELSE 0 END) AS buy_px_contracts,
              SUM(CASE WHEN lower(side)='sell' THEN CAST(size AS DOUBLE)*CAST(price AS DOUBLE) ELSE 0 END) AS sell_px_contracts,
              SUM(CAST(size AS DOUBLE)) AS total_contracts,
              SUM(CAST(size AS DOUBLE)*CAST(price AS DOUBLE)) AS px_contract_turnover,
              SUM(CASE WHEN lower(side)='buy' THEN 1 ELSE 0 END)::BIGINT AS buy_trade_count,
              SUM(CASE WHEN lower(side)='sell' THEN 1 ELSE 0 END)::BIGINT AS sell_trade_count
            FROM read_csv('{str(extracted.resolve())}',
              header=true, auto_detect=false,
              columns={{'instrument_name':'VARCHAR','trade_id':'VARCHAR','side':'VARCHAR','price':'DOUBLE','size':'DOUBLE','created_time':'BIGINT','source':'VARCHAR'}},
              delim=',', quote='"', escape='"', nullstr='')
            WHERE CAST(created_time AS BIGINT) >= {START_MS}
              AND CAST(created_time AS BIGINT) < {END_MS}
              AND lower(side) IN ('buy','sell')
            GROUP BY sec
            ORDER BY sec
          ) TO '{str(out)}' (FORMAT PARQUET, COMPRESSION ZSTD)
        """)
        print(f"TRADES_DONE output={out.stat().st_size}", flush=True)
    finally:
        extracted.unlink(missing_ok=True)
        shutil.rmtree(cache, ignore_errors=True)

def build_join_and_stats() -> dict:
    book_glob = str((BOOK_DIR / "*.parquet").resolve()).replace("'", "''")
    trades = str((ROOT / "trade_seconds.parquet").resolve()).replace("'", "''")
    joined = (ROOT / "joined_seconds.parquet").resolve()
    DB.execute(f"""
      COPY (
        WITH b AS (
          SELECT *, LEAD(sec,1) OVER (ORDER BY sec) AS sec_p1,
                    LEAD(mid,1) OVER (ORDER BY sec) AS mid_p1,
                    LEAD(sec,5) OVER (ORDER BY sec) AS sec_p5,
                    LEAD(mid,5) OVER (ORDER BY sec) AS mid_p5,
                    LEAD(sec,10) OVER (ORDER BY sec) AS sec_p10,
                    LEAD(mid,10) OVER (ORDER BY sec) AS mid_p10,
                    LEAD(sec,30) OVER (ORDER BY sec) AS sec_p30,
                    LEAD(mid,30) OVER (ORDER BY sec) AS mid_p30,
                    LEAD(sec,60) OVER (ORDER BY sec) AS sec_p60,
                    LEAD(mid,60) OVER (ORDER BY sec) AS mid_p60
          FROM (
            SELECT sec,
              arg_max(exchTimeMs, exchTimeMs) AS exchTimeMs,
              arg_max(mid, exchTimeMs) AS mid,
              arg_max(spread, exchTimeMs) AS spread,
              arg_max(spread_bps, exchTimeMs) AS spread_bps,
              arg_max(bid_depth_1, exchTimeMs) AS bid_depth_1, arg_max(ask_depth_1, exchTimeMs) AS ask_depth_1, arg_max(depth_imbalance_1, exchTimeMs) AS depth_imbalance_1,\n              arg_max(bid_depth_5, exchTimeMs) AS bid_depth_5, arg_max(ask_depth_5, exchTimeMs) AS ask_depth_5, arg_max(depth_imbalance_5, exchTimeMs) AS depth_imbalance_5,\n              arg_max(bid_depth_10, exchTimeMs) AS bid_depth_10, arg_max(ask_depth_10, exchTimeMs) AS ask_depth_10, arg_max(depth_imbalance_10, exchTimeMs) AS depth_imbalance_10,\n              arg_max(bid_depth_20, exchTimeMs) AS bid_depth_20, arg_max(ask_depth_20, exchTimeMs) AS ask_depth_20, arg_max(depth_imbalance_20, exchTimeMs) AS depth_imbalance_20,\n              arg_max(bid_depth_50, exchTimeMs) AS bid_depth_50, arg_max(ask_depth_50, exchTimeMs) AS ask_depth_50, arg_max(depth_imbalance_50, exchTimeMs) AS depth_imbalance_50
            FROM read_parquet('{book_glob}') GROUP BY sec
          ) b0
        )
        SELECT b.sec, b.exchTimeMs, b.mid, b.spread, b.spread_bps,
          b.bid_depth_1,b.ask_depth_1,b.depth_imbalance_1,
          b.bid_depth_5,b.ask_depth_5,b.depth_imbalance_5,
          b.bid_depth_10,b.ask_depth_10,b.depth_imbalance_10,
          b.bid_depth_20,b.ask_depth_20,b.depth_imbalance_20,
          b.bid_depth_50,b.ask_depth_50,b.depth_imbalance_50,
          t.trade_count, t.buy_contracts, t.sell_contracts,
          t.total_contracts, t.px_contract_turnover,
          (t.buy_contracts-t.sell_contracts) AS signed_contracts,
          (t.buy_px_contracts-t.sell_px_contracts) AS signed_px_contracts,
          (t.buy_contracts-t.sell_contracts)/NULLIF(t.total_contracts,0) AS flow_imbalance,
          (b.mid_p1/b.mid-1)*10000 AS fwd_1s_bps,
          (b.mid_p5/b.mid-1)*10000 AS fwd_5s_bps,
          (b.mid_p10/b.mid-1)*10000 AS fwd_10s_bps,
          (b.mid_p30/b.mid-1)*10000 AS fwd_30s_bps,
          (b.mid_p60/b.mid-1)*10000 AS fwd_60s_bps,
          CASE WHEN b.sec_p1=b.sec+1 THEN 1 ELSE 0 END AS valid_fwd_1s,
          CASE WHEN b.sec_p5=b.sec+5 THEN 1 ELSE 0 END AS valid_fwd_5s,
          CASE WHEN b.sec_p10=b.sec+10 THEN 1 ELSE 0 END AS valid_fwd_10s,
          CASE WHEN b.sec_p30=b.sec+30 THEN 1 ELSE 0 END AS valid_fwd_30s,
          CASE WHEN b.sec_p60=b.sec+60 THEN 1 ELSE 0 END AS valid_fwd_60s
        FROM b INNER JOIN read_parquet('{trades}') t USING(sec)
      ) TO '{str(joined)}' (FORMAT PARQUET, COMPRESSION ZSTD)
    """)
    row = DB.execute(f"""
      SELECT COUNT(*) n, SUM(trade_count) trades,
        SUM(buy_contracts) buy_contracts, SUM(sell_contracts) sell_contracts,
        MIN(sec) first_sec, MAX(sec) last_sec,
        AVG(spread_bps) mean_spread_bps,
        AVG(depth_imbalance_5) mean_top5_depth_imbalance,
        CORR(CASE WHEN valid_fwd_1s=1 THEN flow_imbalance END,CASE WHEN valid_fwd_1s=1 THEN fwd_1s_bps END) corr_flow_fwd1,
        CORR(CASE WHEN valid_fwd_5s=1 THEN flow_imbalance END,CASE WHEN valid_fwd_5s=1 THEN fwd_5s_bps END) corr_flow_fwd5,
        CORR(CASE WHEN valid_fwd_10s=1 THEN flow_imbalance END,CASE WHEN valid_fwd_10s=1 THEN fwd_10s_bps END) corr_flow_fwd10,
        CORR(CASE WHEN valid_fwd_30s=1 THEN flow_imbalance END,CASE WHEN valid_fwd_30s=1 THEN fwd_30s_bps END) corr_flow_fwd30,
        CORR(CASE WHEN valid_fwd_60s=1 THEN flow_imbalance END,CASE WHEN valid_fwd_60s=1 THEN fwd_60s_bps END) corr_flow_fwd60,
        AVG(CASE WHEN valid_fwd_1s=1 THEN ABS(fwd_1s_bps) END) mean_abs_fwd1_bps,
        AVG(CASE WHEN valid_fwd_5s=1 THEN ABS(fwd_5s_bps) END) mean_abs_fwd5_bps,
        AVG(CASE WHEN valid_fwd_10s=1 THEN ABS(fwd_10s_bps) END) mean_abs_fwd10_bps,
        AVG(CASE WHEN valid_fwd_30s=1 THEN ABS(fwd_30s_bps) END) mean_abs_fwd30_bps,
        AVG(CASE WHEN valid_fwd_60s=1 THEN ABS(fwd_60s_bps) END) mean_abs_fwd60_bps
      FROM read_parquet('{str(joined)}')
    """).fetchdf().iloc[0].to_dict()
    # Flow deciles; each row is a second with at least one trade.
    deciles = DB.execute(f"""
      WITH ranked AS (
        SELECT *, NTILE(10) OVER (ORDER BY flow_imbalance) AS flow_decile
        FROM read_parquet('{str(joined)}')
        WHERE flow_imbalance IS NOT NULL
      )
      SELECT flow_decile, COUNT(*) AS ranked_seconds, SUM(valid_fwd_1s) valid_fwd_1s_seconds,
        AVG(flow_imbalance) mean_flow_imbalance,
        AVG(CASE WHEN valid_fwd_1s=1 THEN fwd_1s_bps END) mean_fwd_1s_bps, AVG(CASE WHEN valid_fwd_5s=1 THEN fwd_5s_bps END) mean_fwd_5s_bps,
        AVG(CASE WHEN valid_fwd_10s=1 THEN fwd_10s_bps END) mean_fwd_10s_bps,
        AVG(CASE WHEN valid_fwd_30s=1 THEN fwd_30s_bps END) mean_fwd_30s_bps,
        AVG(CASE WHEN valid_fwd_60s=1 THEN fwd_60s_bps END) mean_fwd_60s_bps,
        SUM(valid_fwd_5s) valid_fwd_5s_seconds, SUM(valid_fwd_10s) valid_fwd_10s_seconds,
        SUM(valid_fwd_30s) valid_fwd_30s_seconds, SUM(valid_fwd_60s) valid_fwd_60s_seconds,
        AVG(CASE WHEN valid_fwd_1s=1 THEN ABS(fwd_1s_bps) END) mean_abs_fwd_1s_bps,
        AVG(spread_bps) mean_spread_bps, AVG(ask_depth_5) mean_ask_depth_5,
        AVG(bid_depth_5) mean_bid_depth_5
      FROM ranked GROUP BY flow_decile ORDER BY flow_decile
    """).fetchdf()
    deciles.to_csv(ROOT / "flow_deciles.csv", index=False)
    # Liquidity-conditioned response: compare high/low opposing depth within flow sign.
    liquidity = DB.execute(f"""
      WITH x AS (
        SELECT *, NTILE(5) OVER (ORDER BY
          CASE WHEN signed_contracts>0 THEN ask_depth_5 ELSE bid_depth_5 END) AS opposing_depth_quintile
        FROM read_parquet('{str(joined)}')
        WHERE valid_fwd_5s=1 AND signed_contracts<>0
      )
      SELECT opposing_depth_quintile, COUNT(*) AS sample_seconds,
        AVG(ABS(signed_contracts)) mean_abs_signed_contracts,
        AVG(CASE WHEN signed_contracts>0 THEN ask_depth_5 ELSE bid_depth_5 END) mean_opposing_depth_5,
        AVG(SIGN(signed_contracts)*fwd_5s_bps) mean_signed_5s_response_bps,
        AVG(ABS(fwd_5s_bps)) mean_abs_5s_response_bps,
        CORR(signed_contracts,fwd_5s_bps) signed_flow_return_corr
      FROM x GROUP BY opposing_depth_quintile ORDER BY opposing_depth_quintile
    """).fetchdf()
    liquidity.to_csv(ROOT / "liquidity_conditioned_impact.csv", index=False)
    # Compare depth only within similar aggressive-flow-size buckets. This is a
    # transparent stratified control, not a causal estimate.
    depth_by_flow = DB.execute(f"""
      WITH base AS (
        SELECT *,
          CASE WHEN signed_contracts>0 THEN ask_depth_5 ELSE bid_depth_5 END AS opposing_depth,
          NTILE(5) OVER (ORDER BY ABS(signed_contracts)) AS flow_size_quintile
        FROM read_parquet('{str(joined)}')
        WHERE valid_fwd_5s=1 AND signed_contracts<>0
      ), stratified AS (
        SELECT *, NTILE(5) OVER (
          PARTITION BY flow_size_quintile ORDER BY opposing_depth
        ) AS depth_quintile_within_flow
        FROM base
      )
      SELECT flow_size_quintile, depth_quintile_within_flow,
        COUNT(*) sample_seconds,
        AVG(ABS(signed_contracts)) mean_abs_flow_contracts,
        AVG(opposing_depth) mean_opposing_depth_contracts,
        AVG(ABS(fwd_5s_bps)) mean_abs_5s_move_bps,
        AVG(SIGN(signed_contracts)*fwd_5s_bps) mean_signed_5s_response_bps
      FROM stratified
      GROUP BY flow_size_quintile, depth_quintile_within_flow
      ORDER BY flow_size_quintile, depth_quintile_within_flow
    """).fetchdf()
    depth_by_flow.to_csv(ROOT / "depth_conditioned_within_flow_size.csv", index=False)
    # Day-level dependence check. Bootstrap UTC-day correlations rather than
    # treating millions of serially dependent seconds as IID observations.
    daily = DB.execute(f"""
      SELECT CAST(TO_TIMESTAMP(sec) AS DATE) AS utc_date,
        COUNT(*) sample_seconds,
        CORR(flow_imbalance,fwd_1s_bps) corr_flow_fwd1,
        AVG(SIGN(signed_contracts)*fwd_1s_bps) mean_signed_response_1s_bps,
        AVG(ABS(fwd_1s_bps)) mean_abs_move_1s_bps
      FROM read_parquet('{str(joined)}')
      WHERE valid_fwd_1s=1
      GROUP BY utc_date ORDER BY utc_date
    """).fetchdf()
    daily.to_csv(ROOT / "daily_flow_stability.csv", index=False)
    day_corr = daily["corr_flow_fwd1"].dropna().to_numpy()
    if len(day_corr) > 1:
      rng = np.random.default_rng(20261031)
      boot = np.array([rng.choice(day_corr, size=len(day_corr), replace=True).mean()
                       for _ in range(10000)])
      interval = {
        "estimand": "mean UTC-day correlation between flow imbalance and next-1s midpoint return",
        "days": int(len(day_corr)),
        "mean_daily_correlation": float(day_corr.mean()),
        "bootstrap_95pct_percentile_interval": [
          float(np.quantile(boot, 0.025)), float(np.quantile(boot, 0.975))
        ],
        "resamples": 10000,
        "method": "Resample UTC-day correlation estimates with replacement. This is a day-level stability interval, not an event-level IID confidence interval."
      }
      (ROOT / "daily_flow_stability_interval.json").write_text(
        json.dumps(interval, indent=2), encoding="utf-8"
      )
    # Quote/depth and trade activity distributions, plus strict forward coverage.
    fwd = DB.execute(f"""
      SELECT
        SUM(valid_fwd_1s) valid_1s, SUM(valid_fwd_5s) valid_5s,
        SUM(valid_fwd_10s) valid_10s, SUM(valid_fwd_30s) valid_30s,
        SUM(valid_fwd_60s) valid_60s,
        SUM(CASE WHEN valid_fwd_1s=0 THEN 1 ELSE 0 END) invalid_1s,
        SUM(CASE WHEN valid_fwd_60s=0 THEN 1 ELSE 0 END) invalid_60s
      FROM read_parquet('{str(joined)}')
    """).fetchdf().iloc[0].to_dict()
    result = {
      "generated_at_utc": datetime.now(timezone.utc).isoformat(),
      "instrument":"BTC-USDT-SWAP",
      "research_window_utc":{"start":"2026-10-01T00:00:00Z","end_exclusive":"2026-11-01T00:00:00Z"},
      "method":"1-second aggregation. Trade side is OKX taker side. Book features use latest full 50-level row by exchange timestamp within each second. Forward returns use future book mid and are retained only when exact elapsed seconds match the requested horizon.",
      "limitations":[
        "Trade archive ends at 2026-10-31 15:59:59.878 UTC; trade-flow conclusions exclude the final 8 hours.",
        "Book feature quantities are archived contract quantities; contract-value conversion is not applied.",
        "Price-times-contracts is retained only as a proxy and is not labelled USD notional.",
        "Per-second book state is the latest archived row in that second; it is not a full event-by-event causal reconstruction.",
        "Correlations and conditional averages are associations, not causal effects.",
        "Trade seconds only are included in the joined response sample; quiet seconds are not filled with zero flow."
      ],
      "joined_trade_seconds":{k:(None if pd.isna(v) else float(v) if isinstance(v,(np.floating,float)) else int(v) if isinstance(v,(np.integer,int)) else v) for k,v in row.items()},
      "forward_horizon_coverage":{k:(None if pd.isna(v) else int(v)) for k,v in fwd.items()},
      "flow_deciles":deciles.to_dict(orient="records"),
      "liquidity_conditioned_impact":liquidity.to_dict(orient="records")
    }
    (ROOT / "summary_metrics.json").write_text(json.dumps(result,indent=2,default=str),encoding="utf-8")
    return result

def main() -> None:
    for day in range(1,32):
        process_book_day(day)
    process_trades()
    result = build_join_and_stats()
    print(json.dumps({
      "joined_trade_seconds":result["joined_trade_seconds"],
      "forward_horizon_coverage":result["forward_horizon_coverage"],
      "flow_deciles":result["flow_deciles"],
      "liquidity_conditioned_impact":result["liquidity_conditioned_impact"]
    },indent=2,default=str),flush=True)
    print("DEPTH_WITHIN_FLOW_SIZE", flush=True)
    print(pd.read_csv(ROOT / "depth_conditioned_within_flow_size.csv").to_string(index=False), flush=True)
    print("DAILY_FLOW_STABILITY", flush=True)
    print(pd.read_csv(ROOT / "daily_flow_stability.csv").to_string(index=False), flush=True)
    interval_path = ROOT / "daily_flow_stability_interval.json"
    if interval_path.exists():
      print("DAILY_FLOW_STABILITY_INTERVAL", flush=True)
      print(interval_path.read_text(encoding="utf-8"), flush=True)
    # Lightweight charts from decile summary.
    dec = pd.read_csv(ROOT / "flow_deciles.csv")
    for col, filename, ylabel in [
      ("mean_fwd_1s_bps","flow_decile_forward_1s.png","Mean forward 1-second mid return (bps)"),
      ("mean_fwd_5s_bps","flow_decile_forward_5s.png","Mean forward 5-second mid return (bps; exact horizon)"),
      ("mean_fwd_10s_bps","flow_decile_forward_10s.png","Mean forward 10-second mid return (bps; exact horizon)"),
      ("mean_fwd_30s_bps","flow_decile_forward_30s.png","Mean forward 30-second mid return (bps; exact horizon)"),
      ("mean_fwd_60s_bps","flow_decile_forward_60s.png","Mean forward 60-second mid return (bps; exact horizon)"),
      ("mean_abs_fwd_1s_bps","flow_decile_absolute_move.png","Mean absolute forward 1-second mid move (bps)")
    ]:
      plt.figure(figsize=(9,5))
      plt.plot(dec["flow_decile"],dec[col],marker="o")
      plt.xlabel("Taker-flow imbalance decile (1=sell-heavy, 10=buy-heavy)")
      plt.ylabel(ylabel)
      plt.grid(True,alpha=.25)
      plt.tight_layout()
      plt.savefig(ROOT / filename,dpi=180)
      plt.close()
    # Liquidity impact plot and within-flow-size depth stratification.
    liq = pd.read_csv(ROOT / "liquidity_conditioned_impact.csv")
    plt.figure(figsize=(9,5))
    plt.plot(liq["opposing_depth_quintile"],liq["mean_abs_5s_response_bps"],marker="o")
    plt.xlabel("Opposing displayed top-five depth quintile (1=thinnest)")
    plt.ylabel("Mean absolute forward 5-second midpoint move (bps)")
    plt.grid(True,alpha=.25); plt.tight_layout()
    plt.savefig(ROOT / "opposing_depth_vs_abs_move.png",dpi=180); plt.close()
    depth_control = pd.read_csv(ROOT / "depth_conditioned_within_flow_size.csv")
    pivot = depth_control.pivot(index="depth_quintile_within_flow",
                                columns="flow_size_quintile",
                                values="mean_abs_5s_move_bps")
    plt.figure(figsize=(9,5))
    for col in pivot.columns:
      plt.plot(pivot.index,pivot[col],marker="o",label=f"Flow-size Q{col}")
    plt.xlabel("Opposing-depth quintile within flow-size quintile (1=thinnest)")
    plt.ylabel("Mean absolute forward 5-second midpoint move (bps)")
    plt.legend(title="Absolute flow bucket"); plt.grid(True,alpha=.25)
    plt.tight_layout(); plt.savefig(ROOT / "depth_effect_within_flow_size.png",dpi=180); plt.close()
    print(f"ANALYSIS_COMPLETE output={ROOT}",flush=True)

if __name__ == "__main__":
    main()
