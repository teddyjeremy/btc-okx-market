from __future__ import annotations
import json, os
# EXP-0007 next-stage analysis: align closed mark-price returns with lagged OI and positioning.
# Workflow dependencies include scipy for rank correlations.
from pathlib import Path
import numpy as np
import pandas as pd
from huggingface_hub import hf_hub_download

HF_REPO = "ndeda/btc-okx-market-data"
ROOT = Path("research-output/5m-market-context")
ROOT.mkdir(parents=True, exist_ok=True)
LEDGER_PATH = ROOT / "context_enriched_trade_ledger.csv"
CACHE = Path("hf-cache")
CACHE.mkdir(exist_ok=True)

FILES = {
    "mark_price_1m": "normalized/okx/rest/mark_price_1m/2026/10/october_2026.parquet",
    "index_price_1m": "normalized/okx/rest/index_price_1m/2026/10/october_2026.parquet",
    "long_short_accounts_hourly": "normalized/okx/rest/partial/long_short_contract_accounts_1H/2026/10/october_2026.parquet",
    "top_trader_accounts_hourly": "normalized/okx/rest/partial/top_trader_account_ratio_1H/2026/10/october_2026.parquet",
    "top_trader_positions_hourly": "normalized/okx/rest/partial/top_trader_position_ratio_1H/2026/10/october_2026.parquet",
}

def download(rel: str) -> Path:
    return Path(hf_hub_download(repo_id=HF_REPO, repo_type="dataset", filename=rel,
                                cache_dir=str(CACHE), token=os.getenv("HF_TOKEN") or None))

def read_series(name: str, rel: str) -> pd.DataFrame:
    p = download(rel)
    d = pd.read_parquet(p)
    if "ts" not in d.columns:
        raise ValueError(f"{name}: missing ts; columns={list(d.columns)}")
    d = d.copy()
    d["ts_ms"] = pd.to_numeric(d["ts"], errors="coerce")
    d = d.dropna(subset=["ts_ms"]).sort_values("ts_ms").drop_duplicates("ts_ms")
    for col in d.columns:
        if col not in ("ts", "ts_ms"):
            d[col] = pd.to_numeric(d[col], errors="coerce")
    d["ts_utc"] = pd.to_datetime(d["ts_ms"], unit="ms", utc=True)
    return d

def add_changes(df: pd.DataFrame, cols: list[str], lags: list[int]) -> pd.DataFrame:
    d = df.sort_values("ts_ms").copy()
    for col in cols:
        if col not in d.columns:
            continue
        for lag in lags:
            d[f"{col}_pct_change_{lag}"] = d[col].pct_change(lag) * 100.0
            d[f"{col}_change_{lag}"] = d[col].diff(lag)
    return d

def asof_attach(left: pd.DataFrame, right: pd.DataFrame, prefix: str,
                lag_ms: int, cols: list[str]) -> pd.DataFrame:
    if right is None or right.empty:
        return left
    use = right[["ts_ms"] + [c for c in cols if c in right.columns]].copy()
    rename = {c: f"{prefix}_{c}" for c in use.columns if c != "ts_ms"}
    use = use.rename(columns=rename).sort_values("ts_ms")
    x = left.copy()
    x["_join_cutoff_ms"] = pd.to_numeric(x["entry_ms"], errors="coerce") - lag_ms
    x["_row_order"] = np.arange(len(x))
    x = pd.merge_asof(x.sort_values("_join_cutoff_ms"),
                      use, left_on="_join_cutoff_ms", right_on="ts_ms",
                      direction="backward", allow_exact_matches=True)
    return x.sort_values("_row_order").drop(
        columns=["_join_cutoff_ms", "_row_order", "ts_ms"], errors="ignore"
    )

def profit_factor(x: pd.Series) -> float:
    x = pd.to_numeric(x, errors="coerce").dropna()
    gains = x[x > 0].sum()
    losses = -x[x < 0].sum()
    return float(gains / losses) if losses > 0 else np.nan

def main():
    if not LEDGER_PATH.exists():
        raise FileNotFoundError(f"Missing corrected context artifact: {LEDGER_PATH}")
    trades = pd.read_csv(LEDGER_PATH)
    initial_rows = len(trades)
    trades["entry_ms"] = pd.to_numeric(trades["entry_ms"], errors="coerce")
    trades["exit_ms"] = pd.to_numeric(trades["exit_ms"], errors="coerce")
    if trades["entry_ms"].isna().any():
        raise ValueError("Trade ledger contains missing entry_ms")

    coverage = {}

    # Closed mark/index candles: calculate returns and timestamp each feature
    # at the candle close, then use the same conservative 1-hour lag as OI.
    mark = read_series("mark_price_1m", FILES["mark_price_1m"])
    index = read_series("index_price_1m", FILES["index_price_1m"])
    if "close" not in mark or "close" not in index:
        raise ValueError("Mark/index series must contain close")
    price = mark[["ts_ms", "close"]].rename(columns={"close": "mark_close"}).merge(
        index[["ts_ms", "close"]].rename(columns={"close": "index_close"}),
        on="ts_ms", how="inner"
    ).sort_values("ts_ms")
    for hours in [1, 4, 12, 24]:
        minutes = hours * 60
        price[f"mark_return_{hours}h_bps"] = (
            price["mark_close"] / price["mark_close"].shift(minutes) - 1.0
        ) * 10000.0
        price[f"index_return_{hours}h_bps"] = (
            price["index_close"] / price["index_close"].shift(minutes) - 1.0
        ) * 10000.0
    # The source ts is the candle open. Shift to its close/availability time.
    price["ts_ms"] = price["ts_ms"] + 60_000
    price_cols = [f"{kind}_return_{h}h_bps" for kind in ["mark", "index"] for h in [1,4,12,24]]
    trades = asof_attach(trades, price, "price", 3600_000, price_cols)
    coverage["mark_index_1m"] = {
        "mark_rows": int(len(mark)), "index_rows": int(len(index)),
        "first_ts": pd.to_datetime(price["ts_ms"].min(), unit="ms", utc=True).isoformat(),
        "last_ts": pd.to_datetime(price["ts_ms"].max(), unit="ms", utc=True).isoformat(),
        "price_return_join_lag_ms": 3600_000
    }

    # Add changes in account-count and top-trader ratios. The underlying
    # levels already exist in the context ledger; only change columns are joined.
    positioning_specs = [
        ("long_short_accounts_hourly", "ls_accounts_1h", "long_short_account_ratio"),
        ("top_trader_accounts_hourly", "top_accounts_1h", "top_trader_long_short_account_ratio"),
        ("top_trader_positions_hourly", "top_positions_1h", "top_trader_long_short_position_ratio"),
    ]
    for key, prefix, ratio_col in positioning_specs:
        d = read_series(key, FILES[key])
        d = add_changes(d, [ratio_col], [1,4,12,24])
        change_cols = [f"{ratio_col}_pct_change_{lag}" for lag in [1,4,12,24]]
        change_cols += [f"{ratio_col}_change_{lag}" for lag in [1,4,12,24]]
        trades = asof_attach(trades, d, prefix, 3600_000, change_cols)
        coverage[key] = {
            "rows": int(len(d)), "first": d.ts_utc.min().isoformat(),
            "last": d.ts_utc.max().isoformat(), "availability_lag_ms": 3600_000
        }

    # Derived divergence features: account-count ratio versus position-size ratio.
    eps = 1e-12
    def safe_log(col):
        return np.log(pd.to_numeric(trades[col], errors="coerce").clip(lower=eps))
    trades["top_trader_account_vs_position_log_divergence"] = (
        safe_log("top_accounts_1h_top_trader_long_short_account_ratio") -
        safe_log("top_positions_1h_top_trader_long_short_position_ratio")
    )
    trades["all_account_vs_top_position_log_divergence"] = (
        safe_log("ls_accounts_1h_long_short_account_ratio") -
        safe_log("top_positions_1h_top_trader_long_short_position_ratio")
    )
    trades["top_vs_all_account_log_divergence"] = (
        safe_log("top_accounts_1h_top_trader_long_short_account_ratio") -
        safe_log("ls_accounts_1h_long_short_account_ratio")
    )

    # Only Candidate A's unfiltered 30m/60m time-exit trades form the primary
    # state-study sample. One row per replay trade, no filter-expanded duplicates.
    base = trades[
        (trades["candidate"] == "CAND_A_downtrend_midvol_long_mom6_q1") &
        (trades["entry_filter"] == "none") &
        (trades["exit_model"] == "time") &
        (pd.to_numeric(trades["max_hold_minutes"], errors="coerce").isin([30,60]))
    ].copy()
    base["net"] = pd.to_numeric(base["net_after_spread_cost_and_funding_estimate"], errors="coerce")

    quadrant_rows = []
    for hours in [1,4,12,24]:
        price_col = f"price_mark_return_{hours}h_bps"
        for oi_kind in ["contracts", "ccy"]:
            oi_col = f"oi_1h_oi_{oi_kind}_pct_change_{hours}"
            if price_col not in base or oi_col not in base:
                continue
            z = base[["split","max_hold_minutes",price_col,oi_col,"net"]].dropna().copy()
            z = z[(z[price_col] != 0) & (z[oi_col] != 0)]
            if z.empty:
                continue
            z["price_state"] = np.where(z[price_col] > 0, "price_up", "price_down")
            z["oi_state"] = np.where(z[oi_col] > 0, "oi_up", "oi_down")
            z["quadrant"] = z["price_state"] + "_" + z["oi_state"]
            for (split, hold, quadrant), g in z.groupby(["split","max_hold_minutes","quadrant"]):
                r = g["net"].dropna()
                quadrant_rows.append({
                    "horizon_hours": hours, "oi_measure": oi_kind,
                    "split": split, "max_hold_minutes": int(hold),
                    "quadrant": quadrant, "trades": int(len(r)),
                    "win_rate": float((r > 0).mean()) if len(r) else np.nan,
                    "mean_net_bps": float(r.mean()) if len(r) else np.nan,
                    "median_net_bps": float(r.median()) if len(r) else np.nan,
                    "profit_factor": profit_factor(r),
                    "mean_price_return_bps": float(g[price_col].mean()),
                    "mean_oi_change_pct": float(g[oi_col].mean())
                })
    quadrants = pd.DataFrame(quadrant_rows)
    quadrants.to_csv(ROOT / "price_oi_quadrants.csv", index=False)

    # Correlation and quartile summaries for positioning levels, changes and
    # divergence. Quartiles are descriptive; small cells are not rules.
    position_metrics = [
        "ls_accounts_1h_long_short_account_ratio",
        "top_accounts_1h_top_trader_long_short_account_ratio",
        "top_positions_1h_top_trader_long_short_position_ratio",
        "top_trader_account_vs_position_log_divergence",
        "all_account_vs_top_position_log_divergence",
        "top_vs_all_account_log_divergence",
    ]
    for prefix, ratio_col in [
        ("ls_accounts_1h","long_short_account_ratio"),
        ("top_accounts_1h","top_trader_long_short_account_ratio"),
        ("top_positions_1h","top_trader_long_short_position_ratio")
    ]:
        position_metrics += [f"{prefix}_{ratio_col}_pct_change_{lag}" for lag in [1,4,12,24]]
        position_metrics += [f"{prefix}_{ratio_col}_change_{lag}" for lag in [1,4,12,24]]

    correlation_rows = []
    quartile_rows = []
    for (split, hold), g in base.groupby(["split","max_hold_minutes"]):
        for metric in position_metrics:
            if metric not in g.columns:
                continue
            z = g[[metric,"net"]].replace([np.inf,-np.inf],np.nan).dropna()
            if len(z) >= 8 and z[metric].nunique() > 1:
                correlation_rows.append({
                    "split": split, "max_hold_minutes": int(hold), "metric": metric,
                    "n": int(len(z)),
                    "spearman": float(z[metric].corr(z["net"], method="spearman")),
                    "pearson": float(z[metric].corr(z["net"]))
                })
                if len(z) >= 12 and z[metric].nunique() >= 4:
                    try:
                        z = z.assign(quartile=pd.qcut(z[metric], 4, labels=False, duplicates="drop"))
                        for q, qg in z.groupby("quartile"):
                            r = qg["net"]
                            quartile_rows.append({
                                "split": split, "max_hold_minutes": int(hold),
                                "metric": metric, "quartile": int(q), "trades": int(len(r)),
                                "mean_net_bps": float(r.mean()), "median_net_bps": float(r.median()),
                                "win_rate": float((r > 0).mean())
                            })
                    except ValueError:
                        pass

    pd.DataFrame(correlation_rows).to_csv(ROOT / "positioning_divergence_correlations.csv", index=False)
    pd.DataFrame(quartile_rows).to_csv(ROOT / "positioning_divergence_quartiles.csv", index=False)

    # Preserve the enriched ledger with added price-return and positioning changes.
    trades.to_csv(ROOT / "context_enriched_trade_ledger_price_oi_v4.csv", index=False)

    metadata = {
        "source_context_run": "49494053460",
        "candidate": "CAND_A_downtrend_midvol_long_mom6_q1",
        "base_trade_rows": int(len(base)),
        "input_trade_ledger_rows": int(initial_rows),
        "output_trade_ledger_rows": int(len(trades)),
        "rows_preserved": bool(len(trades) == initial_rows),
        "price_oi_alignment_policy": "Mark/index returns are computed from closed 1m candles; their availability timestamp is candle open + 1m; joined with 1h lag to align with hourly OI availability lag.",
        "positioning_change_lag_ms": 3600_000,
        "quadrant_rows": int(len(quadrants)),
        "positioning_correlation_rows": int(len(correlation_rows)),
        "coverage": coverage
    }
    (ROOT / "price_oi_positioning_metadata.json").write_text(json.dumps(metadata, indent=2))
    print("PRICE_OI_QUADRANTS", len(quadrants))
    print("POSITIONING_CORRELATIONS", len(correlation_rows))
    print("TRADE_ROWS_PRESERVED", len(trades) == initial_rows, len(trades))
    print("BASE_CANDIDATE_A_ROWS", len(base))

if __name__ == "__main__":
    main()
