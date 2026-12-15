#!/usr/bin/env python3
"""Summarize EXP-0022 static 5000-level depth-walk costs for EXP-0021 trades."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT = Path("research-output/exp0022")
REPLAY = Path("replay-input")
DEPTH = ROOT / "depth"
OUT = ROOT / "summary"
OUT.mkdir(parents=True, exist_ok=True)
SIZES = [1, 5, 10, 25, 50, 100, 250, 500, 1000]
FEES = [0.0, 1.0, 2.0]
STRESS = 2.0


def main():
    trade_files = list(REPLAY.rglob("trade_ledger.csv"))
    if not trade_files:
        raise FileNotFoundError("EXP-0021 trade_ledger.csv missing")
    trades = pd.read_csv(trade_files[0])
    trades = trades[
        trades.config.isin(["candidate_obv_high_and_atr_low", "four_hour_up_only_comparator"])
        & trades.horizon_min.isin([60, 120])
    ].copy()
    trades = trades.sort_values(["config", "horizon_min", "split", "entry_sec"]).reset_index(drop=True)
    events = pd.read_csv(ROOT / "event_map.csv")

    depth_frames = []
    for path in sorted(DEPTH.glob("depth5000_reconstructed_events_*.csv")):
        frame = pd.read_csv(path)
        # The shared EXP-0019 parser numbers event_id from zero separately
        # for each UTC date. Preserve that date-local identity: global event_id
        # values in event_map.csv must never be joined directly to these files.
        frame["event_date"] = path.stem.replace("depth5000_reconstructed_events_", "")
        frame = frame.rename(columns={"event_id": "day_event_id"})
        depth_frames.append(frame)
    if not depth_frames:
        raise FileNotFoundError("No reconstructed depth event files")
    depth = pd.concat(depth_frames, ignore_index=True)
    meta_files = sorted(DEPTH.glob("metadata_*.json"))
    date_meta = [json.loads(p.read_text()) for p in meta_files]

    # Recreate the exact per-day row order used by analyze_exp0019_depth_walk_execution.py.
    events["event_date"] = pd.to_datetime(events["entry_sec"], unit="s", utc=True).dt.strftime("%Y-%m-%d")
    events["day_event_id"] = events.groupby("event_date", sort=False).cumcount()
    depth = depth.drop_duplicates(["event_date", "day_event_id"], keep="last")
    events = events.merge(depth, on=["event_date", "day_event_id"], how="left", suffixes=("", "_book"))
    events.to_csv(OUT / "event_depth_audit.csv", index=False)

    indexed = events.set_index("event_id")
    rows = []
    for trade in trades.itertuples(index=False):
        key = f"{trade.config}|{int(trade.horizon_min)}|{trade.split}|{int(trade.entry_sec)}"
        pair = events[events.trade_key == key]
        entry = pair[pair.leg == "entry"]
        exit_ = pair[pair.leg == "exit"]
        if len(entry) != 1 or len(exit_) != 1:
            continue
        en, ex = entry.iloc[0], exit_.iloc[0]
        base = {
            "trade_key": key, "config": trade.config, "horizon_min": int(trade.horizon_min),
            "split": trade.split, "decision_date": trade.decision_date,
            "entry_sec": int(trade.entry_sec), "exit_sec": int(trade.exit_sec),
            "entry_book_age_sec": en.get("state_age_seconds", np.nan),
            "exit_book_age_sec": ex.get("state_age_seconds", np.nan),
            "entry_bid_levels": en.get("bid_levels_available", np.nan),
            "exit_ask_levels": ex.get("ask_levels_available", np.nan),
            "entry_mid": en.get("mid", np.nan), "exit_mid": ex.get("mid", np.nan),
            "old_top_of_book_return_bps": float(trade.gross_net_bps),
            "entry_bid_depth50_native": en.get("bid_depth_levels_50", np.nan),
            "exit_ask_depth50_native": ex.get("ask_depth_levels_50", np.nan),
            "entry_bid_depth5000_native": en.get("bid_depth_levels_5000", np.nan),
            "exit_ask_depth5000_native": ex.get("ask_depth_levels_5000", np.nan),
        }
        if np.isfinite(base["entry_mid"]) and np.isfinite(base["exit_mid"]) and base["exit_mid"] > 0:
            mid_return = (base["entry_mid"] / base["exit_mid"] - 1) * 10000
        else:
            mid_return = np.nan
        for size in SIZES:
            bid_impact = en.get(f"bid_sweep_{size}_native_units_impact_bps", np.nan)
            ask_impact = ex.get(f"ask_sweep_{size}_native_units_impact_bps", np.nan)
            if pd.notna(bid_impact) and pd.notna(ask_impact) and np.isfinite(mid_return):
                depth_return = mid_return - float(bid_impact) - float(ask_impact)
                total_impact = float(bid_impact) + float(ask_impact)
            else:
                depth_return, total_impact = np.nan, np.nan
            for fee in FEES:
                rows.append({
                    **base, "size_native_units": size,
                    "midpoint_return_bps": mid_return,
                    "entry_bid_sweep_impact_bps": bid_impact,
                    "exit_ask_sweep_impact_bps": ask_impact,
                    "total_depth_sweep_cost_bps": total_impact,
                    "depth_aware_gross_return_bps": depth_return,
                    "extra_round_trip_stress_bps": STRESS,
                    "extra_fee_per_side_bps": fee,
                    "net_return_bps": depth_return - STRESS - 2 * fee if pd.notna(depth_return) else np.nan,
                })
    ledger = pd.DataFrame(rows)
    if ledger.empty:
        raise ValueError("No paired trade depth results; check event map and reconstruction outputs")
    ledger.to_csv(OUT / "depth_aware_trade_ledger.csv", index=False)

    summaries = []
    group_cols = ["config", "horizon_min", "split", "size_native_units", "extra_fee_per_side_bps"]
    for keys, g in ledger.groupby(group_cols, dropna=False):
        valid = g.dropna(subset=["net_return_bps"])
        net = valid.net_return_bps
        costs = valid.total_depth_sweep_cost_bps
        summaries.append({
            **dict(zip(group_cols, keys)),
            "trades_requested": len(g), "trades_fully_sweepable": len(valid),
            "fill_coverage_pct": len(valid) / len(g) * 100 if len(g) else np.nan,
            "mean_net_bps": net.mean() if len(net) else np.nan,
            "median_net_bps": net.median() if len(net) else np.nan,
            "win_rate_pct": (net > 0).mean() * 100 if len(net) else np.nan,
            "profit_factor": net[net > 0].sum() / -net[net < 0].sum() if (net < 0).any() else np.nan,
            "p10_net_bps": net.quantile(.10) if len(net) else np.nan,
            "p90_net_bps": net.quantile(.90) if len(net) else np.nan,
            "p99_net_bps": net.quantile(.99) if len(net) else np.nan,
            "mean_depth_cost_bps": costs.mean() if len(costs) else np.nan,
            "median_depth_cost_bps": costs.median() if len(costs) else np.nan,
            "p90_depth_cost_bps": costs.quantile(.90) if len(costs) else np.nan,
            "p99_depth_cost_bps": costs.quantile(.99) if len(costs) else np.nan,
            "median_entry_book_age_sec": valid.entry_book_age_sec.median() if len(valid) else np.nan,
            "median_exit_book_age_sec": valid.exit_book_age_sec.median() if len(valid) else np.nan,
        })
    pd.DataFrame(summaries).to_csv(OUT / "depth_execution_summary.csv", index=False)

    daily = ledger.dropna(subset=["net_return_bps"]).groupby(
        ["config", "horizon_min", "split", "size_native_units", "extra_fee_per_side_bps", "decision_date"]
    ).agg(trades=("net_return_bps", "size"), net_sum_bps=("net_return_bps", "sum"),
         net_mean_bps=("net_return_bps", "mean")).reset_index()
    daily.to_csv(OUT / "daily_depth_performance.csv", index=False)

    metadata = {
        "experiment": "EXP-0022 full-depth book-walk audit of EXP-0021 filtered short replay",
        "source_trade_ledger": "EXP-0021 run 49536334613",
        "configurations": ["candidate_obv_high_and_atr_low", "four_hour_up_only_comparator"],
        "horizons_minutes": [60, 120],
        "requested_sizes_native_units": SIZES,
        "fees_per_side_bps": FEES,
        "extra_round_trip_stress_bps": STRESS,
        "depth_calculation": "Short entry sells into bid book; exit cover buys into ask book. Midpoint-to-sweep VWAP impacts are deducted once. No old top-of-book spread is subtracted again.",
        "book_dates_reconstructed": len(date_meta),
        "book_reconstruction_metadata": date_meta,
        "unit_warning": "All book quantities remain native exchange units; do not label BTC or USD until contract-size conversion is verified.",
        "limitations": ["Static snapshots do not model queue, latency, cancellations, hidden liquidity, partial fills or evolving book during sweep.",
                       "Funding excluded; additional fee scenarios are sensitivities, not a verified account fee tier.",
                       "October later segment was previously inspected and is not pristine holdout.",
                       "No strategy promotion is authorized by this execution-cost audit."]
    }
    (OUT / "metadata.json").write_text(json.dumps(metadata, indent=2))
    print(json.dumps({
        "trades_selected": len(trades), "event_rows_requested": len(events),
        "depth_event_rows": len(depth), "trade_size_rows": len(ledger),
        "dates_reconstructed": len(date_meta),
        "fully_sweepable_by_size": ledger.groupby("size_native_units").net_return_bps.apply(lambda x: int(x.notna().sum())).to_dict()
    }, indent=2), flush=True)


if __name__ == "__main__":
    main()
