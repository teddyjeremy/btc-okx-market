#!/usr/bin/env python3
"""Day-cluster bootstrap for selected EXP-0012 feature quartile contrasts.

Input is the compact EXP-0007 enriched trade ledger. The script deliberately
uses the frozen, unfiltered 60-minute stop/target rows. Quartile cut-points are
computed within each candidate/split; day clusters, not individual trades, are
resampled. This is exploratory inference, not multiple-testing-adjusted proof.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import numpy as np
import pandas as pd

OUTCOME = "net_after_spread_cost_and_funding_estimate"
TESTS = {
    "CAND_A_downtrend_midvol_long_mom6_q1": [
        "oi_1h_oi_contracts_pct_change_24",
        "oi_1h_oi_contracts_pct_change_12",
        "bid_depth_20",
    ],
    "CAND_B_range_midvol_short_mom3_q4": [
        "oi_1h_oi_contracts_pct_change_4",
        "oi_1d_oi_contracts_pct_change_1",
        "ask_order_count_50",
    ],
    "CAND_C_downtrend_midvol_short_mom3_q5": [
        "oi_1h_oi_contracts_pct_change_24",
        "spread_bps",
        "top_positions_1h_top_trader_long_short_position_ratio",
    ],
    "CAND_D_range_midvol_short_mom6_q4": [
        "opposing_depth_5",
        "oi_1h_oi_contracts_pct_change_1",
        "spread_bps",
    ],
}

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", default="exp0013_day_cluster_bootstrap.csv")
    ap.add_argument("--replicates", type=int, default=1500)
    ap.add_argument("--seed", type=int, default=20261215)
    args = ap.parse_args()
    df = pd.read_csv(args.input)
    df = df[(df.entry_filter == "none") &
            (df.exit_model == "stop_target") &
            (pd.to_numeric(df.max_hold_minutes, errors="coerce") == 60)].copy()
    df["day"] = pd.to_datetime(df.entry_sec, unit="s", utc=True).dt.strftime("%Y-%m-%d")
    rng = np.random.default_rng(args.seed)
    rows = []
    for candidate, features in TESTS.items():
        for split, group in df[df.candidate == candidate].groupby("split"):
            for feature in features:
                if feature not in group:
                    continue
                z = group[[feature, OUTCOME, "day"]].replace(
                    [np.inf, -np.inf], np.nan).dropna().copy()
                if len(z) < 60 or z[feature].nunique() < 4:
                    continue
                z["quartile"] = pd.qcut(z[feature], 4, labels=False, duplicates="drop")
                qlo, qhi = z.quartile.min(), z.quartile.max()
                low, high = z[z.quartile == qlo], z[z.quartile == qhi]
                observed = high[OUTCOME].mean() - low[OUTCOME].mean()
                days = z.day.unique()
                by_day = {day: chunk for day, chunk in z.groupby("day")}
                boot = []
                for _ in range(args.replicates):
                    sampled_days = rng.choice(days, size=len(days), replace=True)
                    sample = pd.concat([by_day[day] for day in sampled_days], ignore_index=True)
                    lo = sample.loc[sample.quartile == qlo, OUTCOME]
                    hi = sample.loc[sample.quartile == qhi, OUTCOME]
                    if len(lo) and len(hi):
                        boot.append(hi.mean() - lo.mean())
                ci = np.quantile(boot, [0.025, 0.975]) if boot else [np.nan, np.nan]
                rows.append({
                    "candidate": candidate, "split": split, "feature": feature,
                    "n": len(z), "days": len(days),
                    "q1_n": len(low), "q1_mean_net_bps": low[OUTCOME].mean(),
                    "q4_n": len(high), "q4_mean_net_bps": high[OUTCOME].mean(),
                    "q4_minus_q1_mean_net_bps": observed,
                    "day_cluster_bootstrap_95_low": ci[0],
                    "day_cluster_bootstrap_95_high": ci[1],
                    "bootstrap_replicates": len(boot),
                    "seed": args.seed,
                })
    result = pd.DataFrame(rows)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.output, index=False)
    print(result.to_string(index=False))

if __name__ == "__main__":
    main()
