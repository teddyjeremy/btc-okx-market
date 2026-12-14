from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path("research-output/5m-regime-discovery")
SOURCE = Path("research-output/5m-strategy-discovery/five_minute_bars_and_features.parquet")
ROOT.mkdir(parents=True, exist_ok=True)
DEV_START = pd.Timestamp("2026-10-01", tz="UTC").timestamp()
DEV_END = pd.Timestamp("2026-10-21", tz="UTC").timestamp()
VAL_END = pd.Timestamp("2026-11-01", tz="UTC").timestamp()
HORIZONS = ["5m", "15m", "30m", "60m", "90m", "120m", "180m"]
MOMENTUM_FEATURES = ["momentum_3bars_bps", "momentum_6bars_bps"]

def finite_quantile(s, q):
    x = pd.to_numeric(s, errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
    return float(x.quantile(q)) if len(x) else float("nan")

def add_regimes(df):
    dev = df[(df.bar_start >= DEV_START) & (df.bar_start < DEV_END) & df.eligible_bar]
    # Thresholds are learned only on the earlier development period and then frozen.
    trend_abs = finite_quantile(dev.htf_1h_trend_3period_bps.abs(), .60)
    vol_low = finite_quantile(dev.htf_1h_volatility_8periods, .30)
    vol_high = finite_quantile(dev.htf_1h_volatility_8periods, .70)
    trend = df.htf_1h_trend_3period_bps
    vol = df.htf_1h_volatility_8periods
    df = df.copy()
    df["regime_1h"] = np.select(
        [trend > trend_abs, trend < -trend_abs],
        ["trend_up", "trend_down"], default="range_or_weak_trend")
    df["volatility_regime_1h"] = np.select(
        [vol <= vol_low, vol >= vol_high],
        ["low_volatility", "high_volatility"], default="middle_volatility")
    df["market_regime"] = df.regime_1h.astype(str) + "__" + df.volatility_regime_1h.astype(str)
    invalid_regime = trend.isna() | vol.isna()
    df.loc[invalid_regime, ["regime_1h", "volatility_regime_1h", "market_regime"]] = np.nan
    thresholds = {
        "method": "1h trend strength and 1h realised volatility thresholds estimated on Oct 1-20 development only, then frozen",
        "trend_abs_q60_bps": trend_abs,
        "volatility_q30": vol_low,
        "volatility_q70": vol_high,
        "development_start_utc": "2026-10-01T00:00:00Z",
        "development_end_utc_exclusive": "2026-10-21T00:00:00Z",
        "later_segment_end_utc_exclusive": "2026-11-01T00:00:00Z",
        "caution": "October 21-31 was inspected in previous experiments and is not a pristine holdout."
    }
    return df, thresholds

def metric_row(z, outcome, direction, regime, feature, bucket, confirm, split):
    r = pd.to_numeric(z[outcome], errors="coerce").dropna() * direction
    if len(r) == 0:
        return None
    wins, losses = r[r > 0], r[r < 0]
    gp, gl = float(wins.sum()), float(-losses.sum())
    daily = z.loc[r.index, ["bar_start"]].copy()
    daily["r"] = r.to_numpy()
    daily["day"] = pd.to_datetime(daily.bar_start, unit="s", utc=True).dt.date
    daily_means = daily.groupby("day").r.mean()
    return {
        "split": split, "market_regime": regime, "direction": "long" if direction == 1 else "short",
        "momentum_feature": feature, "momentum_bucket": bucket, "one_minute_confirmation": confirm,
        "horizon": outcome.replace("fwd_", "").replace("_bps", ""),
        "n": int(len(r)), "mean_directional_bps": float(r.mean()),
        "median_directional_bps": float(r.median()), "win_rate": float((r > 0).mean()),
        "average_win_bps": float(wins.mean()) if len(wins) else None,
        "average_loss_bps": float(losses.mean()) if len(losses) else None,
        "profit_factor_gross_midpoint": gp / gl if gl > 0 else None,
        "p05_bps": float(r.quantile(.05)), "p95_bps": float(r.quantile(.95)),
        "mean_daily_bps": float(daily_means.mean()) if len(daily_means) else None,
        "median_daily_bps": float(daily_means.median()) if len(daily_means) else None,
        "positive_days_pct": float((daily_means > 0).mean()) if len(daily_means) else None,
        "days": int(len(daily_means))
    }

def main():
    if not SOURCE.exists():
        raise FileNotFoundError(f"Missing discovery output: {SOURCE}")
    df = pd.read_parquet(SOURCE)
    required = ["bar_start", "eligible_bar", "htf_1h_trend_3period_bps",
                "htf_1h_volatility_8periods", "momentum_3bars_bps",
                "momentum_6bars_bps", "m1_5m_return_bps",
                "m1_directional_consistency", "m1_flow_imbalance_5m",
                "m1_last_flow_imbalance"] + [f"fwd_{h}_bps" for h in HORIZONS]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required features: {missing}")
    df, thresholds = add_regimes(df)
    df = df[df.eligible_bar].copy()
    dev = df[(df.bar_start >= DEV_START) & (df.bar_start < DEV_END)].copy()
    val = df[(df.bar_start >= DEV_END) & (df.bar_start < VAL_END)].copy()
    confirmations = {
        "none": lambda x, sign: pd.Series(True, index=x.index),
        "m1_path_agrees": lambda x, sign: x.m1_5m_return_bps * sign > 0,
        "m1_consistency_ge_0_8": lambda x, sign: x.m1_directional_consistency >= .8,
        "m1_flow_agrees": lambda x, sign: x.m1_flow_imbalance_5m * sign > 0,
        "m1_final_minute_flow_agrees": lambda x, sign: x.m1_last_flow_imbalance * sign > 0,
        "m1_path_and_flow_agree": lambda x, sign: (x.m1_5m_return_bps * sign > 0) & (x.m1_flow_imbalance_5m * sign > 0)
    }
    rows = []
    for split, part in [("development", dev), ("later_period_previously_inspected", val)]:
        for feature in MOMENTUM_FEATURES:
            cuts = np.unique([finite_quantile(dev[feature], q) for q in [.2, .4, .6, .8]])
            if len(cuts) < 3:
                continue
            bucket = pd.Series(np.searchsorted(cuts, part[feature].to_numpy(), side="right") + 1, index=part.index)
            for regime, rg in part.groupby("market_regime", dropna=False):
                for b in range(1, len(cuts) + 2):
                    base = rg[bucket.loc[rg.index] == b]
                    if base.empty:
                        continue
                    for sign in [1, -1]:
                        for cname, cfn in confirmations.items():
                            z = base[cfn(base, sign).fillna(False)]
                            if len(z) < 20:
                                continue
                            for h in HORIZONS:
                                row = metric_row(z, f"fwd_{h}_bps", sign, str(regime), feature, int(b), cname, split)
                                if row:
                                    rows.append(row)
    result = pd.DataFrame(rows)
    result.to_csv(ROOT / "regime_conditioned_outcomes.csv", index=False)
    summary = (df.groupby(["market_regime"], dropna=False)
        .agg(observations=("bar_start", "size"),
             first_bar=("bar_start", "min"), last_bar=("bar_start", "max"),
             mean_5m_range_bps=("bar_range_bps", "mean"),
             mean_5m_spread_bps=("mean_spread_bps", "mean"),
             mean_flow_imbalance=("flow_imbalance", "mean"),
             mean_1h_trend_bps=("htf_1h_trend_3period_bps", "mean"),
             mean_1h_volatility=("htf_1h_volatility_8periods", "mean"))
        .reset_index())
    summary.to_csv(ROOT / "regime_coverage_summary.csv", index=False)
    (ROOT / "regime_thresholds.json").write_text(json.dumps(thresholds, indent=2))
    meta = {
        "rows_input": int(len(df)), "development_rows": int(len(dev)), "later_rows": int(len(val)),
        "rows_without_completed_1h_regime": int(df.market_regime.isna().sum()),
        "regimes": sorted(df.market_regime.dropna().unique().tolist()),
        "momentum_features": MOMENTUM_FEATURES, "momentum_quantiles": [.2, .4, .6, .8],
        "one_minute_confirmations": list(confirmations),
        "horizons": HORIZONS, "output_rows": int(len(result)),
        "method": "Conditional fixed-horizon midpoint outcomes by completed 1h trend/volatility regime, 5m momentum quantile, long/short direction and individual 1m path/flow confirmations. All thresholds are estimated on Oct 1-20 development and frozen.",
        "limitations": [
            "This is conditional outcome discovery, not a complete trade replay or executable P&L.",
            "Fixed-horizon observations overlap; rows are not independent trades.",
            "No fees, spread crossing, slippage, funding, stops, targets, or position management are applied.",
            "October 21-31 was previously inspected and is not a pristine holdout.",
            "One month and one instrument cannot establish a durable edge.",
            "A regime cell with few observations or days is exploratory only."
        ]
    }
    (ROOT / "regime_discovery_metadata.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2))
    if not result.empty:
        cols = ["split", "market_regime", "direction", "momentum_feature", "momentum_bucket",
                "one_minute_confirmation", "horizon", "n", "mean_directional_bps",
                "win_rate", "profit_factor_gross_midpoint", "positive_days_pct"]
        print(result.sort_values(["split", "n"], ascending=[True, False])[cols].head(100).to_string(index=False))

if __name__ == "__main__":
    main()
