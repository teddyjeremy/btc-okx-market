#!/usr/bin/env python3
"""EXP-0009 frozen-entry context diagnostic.

Reads the corrected EXP-0007 context ledger, freezes Candidate A's
completed-5m-return-confirmed 60m time-exit entries, and reports descriptive
feature diagnostics. No thresholds are optimized and no filter is promoted.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd

CANDIDATE = "CAND_A_downtrend_midvol_long_mom6_q1"
ENTRY_FILTER = "m1_5m_return_agrees"
OUTCOME = "net_after_spread_cost_and_funding_estimate"
FEATURES = {
    "Liquidity": [
        "spread_bps", "microprice_basis_bps", "bid_depth_10", "ask_depth_10",
        "bid_depth_10_change_60s", "ask_depth_10_change_60s", "pressure_ratio",
    ],
    "Flow": ["flow_imbalance", "signed_flow", "total_flow", "trade_count"],
    "Open interest": [
        "oi_1h_oi_contracts_pct_change_1", "oi_1h_oi_contracts_pct_change_4",
        "oi_1h_oi_contracts_pct_change_12", "oi_1h_oi_contracts_pct_change_24",
    ],
    "Positioning": [
        "ls_accounts_1h_long_short_account_ratio",
        "top_accounts_1h_top_trader_long_short_account_ratio",
        "top_positions_1h_top_trader_long_short_position_ratio",
    ],
    "Basis and funding": [
        "mark_index_mark_index_premium_bps", "funding_funding_rate",
    ],
}

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--output", default="research-output/exp0009")
    args = ap.parse_args()
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    d = pd.read_csv(args.ledger)
    required = {"candidate", "entry_filter", "exit_model", "max_hold_minutes",
                "entry_sec", "split", OUTCOME}
    missing = sorted(required - set(d.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    m = (
        d.candidate.eq(CANDIDATE)
        & d.entry_filter.eq(ENTRY_FILTER)
        & d.exit_model.eq("time")
        & pd.to_numeric(d.max_hold_minutes, errors="coerce").eq(60)
    )
    a = d.loc[m].copy()
    if a.empty:
        raise ValueError("Frozen Candidate A selection returned zero rows")
    if a.entry_sec.duplicated().any():
        raise ValueError("Duplicate entry timestamps in frozen event sample")
    a[OUTCOME] = pd.to_numeric(a[OUTCOME], errors="coerce")
    summaries, diagnostics = [], []
    for i, (split, g) in enumerate(a.groupby("split", sort=True)):
        y = g[OUTCOME].dropna()
        if len(y) == 0:
            continue
        rng = np.random.default_rng(20261215 + i)
        boot = np.array([rng.choice(y.to_numpy(), len(y), replace=True).mean()
                         for _ in range(20000)])
        gains, losses = y[y > 0].sum(), abs(y[y < 0].sum())
        summaries.append({
            "split": split, "n": len(y),
            "unique_entries": int(g.entry_sec.nunique()),
            "mean_net_bps": y.mean(), "median_net_bps": y.median(),
            "win_rate": (y > 0).mean(),
            "profit_factor": gains / losses if losses else np.nan,
            "mean_bootstrap_95_low": np.quantile(boot, .025),
            "mean_bootstrap_95_high": np.quantile(boot, .975),
            "best_trade_bps": y.max(), "worst_trade_bps": y.min(),
        })
        for family, cols in FEATURES.items():
            for feature in cols:
                if feature not in g:
                    continue
                x = pd.to_numeric(g[feature], errors="coerce")
                z = pd.DataFrame({"x": x, "y": g[OUTCOME]}).dropna()
                if len(z) < 5 or z.x.nunique() < 3:
                    continue
                low, high = z.x.quantile(.25), z.x.quantile(.75)
                lo, hi = z.loc[z.x <= low, "y"], z.loc[z.x >= high, "y"]
                diagnostics.append({
                    "split": split, "family": family, "feature": feature,
                    "n": len(z), "spearman_rho": z.x.corr(z.y, method="spearman"),
                    "bottom_quartile_n": len(lo),
                    "bottom_quartile_mean_net_bps": lo.mean(),
                    "bottom_quartile_win_rate": (lo > 0).mean(),
                    "top_quartile_n": len(hi),
                    "top_quartile_mean_net_bps": hi.mean(),
                    "top_quartile_win_rate": (hi > 0).mean(),
                })
    pd.DataFrame(summaries).to_csv(out / "candidate_a_baseline_summary.csv", index=False)
    pd.DataFrame(diagnostics).to_csv(out / "candidate_a_feature_diagnostics.csv", index=False)
    a.to_csv(out / "candidate_a_frozen_60m_trades.csv", index=False)
    metadata = {
        "experiment": "EXP-0009 frozen-entry mechanism diagnostic",
        "source_ledger": args.ledger,
        "source_rows": len(d), "selected_rows": len(a),
        "unique_entry_events": int(a.entry_sec.nunique()),
        "selection": {"candidate": CANDIDATE, "entry_filter": ENTRY_FILTER,
                      "exit_model": "time", "max_hold_minutes": 60},
        "outcome": OUTCOME,
        "caveats": [
            "October 21-31 was previously inspected; it is not an untouched holdout.",
            "Only 40 events; feature correlations and quartiles are exploratory and multiple-testing-prone.",
            "OI and positioning availability varies by feature and segment.",
            "Outcome includes spread crossing, additional 2 bps cost stress and provisional funding estimate.",
            "No incremental feature filter is promoted by this experiment.",
        ],
    }
    (out / "metadata.json").write_text(json.dumps(metadata, indent=2))
    print(pd.DataFrame(summaries).to_string(index=False))
    print(f"Selected {len(a)} unique events; wrote diagnostics to {out}")

if __name__ == "__main__":
    main()
