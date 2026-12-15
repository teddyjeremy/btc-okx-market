#!/usr/bin/env python3
"""EXP-0021: non-overlapping replay of frozen EXP-0020 indicator filters."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

PANEL = Path("input/btc_5m_panel_with_technical_indicators.parquet")
SOURCE = Path("input/q3_joined.parquet")
OUT = Path("research-output/exp0021-indicator-filter-replay")
OUT.mkdir(parents=True, exist_ok=True)

# All thresholds are frozen from EXP-0017/0020 development results.
VOL_Q25 = 16.269240521602423
VOL_Q75 = 36.964835953205835
RET4H_Q75 = 32.089455228193822
OBV_Z50_MEDIAN = 0.278657
ATR7_MEDIAN_BPS = 10.785648
EXTRA_SLIPPAGE_STRESS_BPS = 2.0
FEE_PER_SIDE_SCENARIOS_BPS = (0.0, 1.0, 2.0)
TIME_EXITS_MIN = (30, 60, 90, 120, 180)
MAX_ENTRY_DELAY_SEC = 5
MAX_EXIT_DELAY_SEC = 5


def metrics(g, fee_side):
    x = g.sort_values("entry_sec").copy()
    net = x.gross_net_bps - EXTRA_SLIPPAGE_STRESS_BPS - 2 * fee_side
    wins, losses = net[net > 0], net[net < 0]
    cum = net.cumsum().to_numpy()
    peak = np.maximum.accumulate(np.r_[0.0, cum])[1:]
    dd = peak - cum
    gross_profit = float(wins.sum())
    gross_loss = float(-losses.sum())
    return {
        "trades": len(x), "active_days": int(x.decision_date.nunique()),
        "mean_net_bps": float(net.mean()) if len(net) else None,
        "median_net_bps": float(net.median()) if len(net) else None,
        "win_rate_pct": float((net > 0).mean() * 100) if len(net) else None,
        "profit_factor": gross_profit / gross_loss if gross_loss > 0 else None,
        "sum_net_bps": float(net.sum()) if len(net) else None,
        "max_drawdown_bps": float(dd.max()) if len(dd) else None,
        "p10_net_bps": float(net.quantile(.10)) if len(net) else None,
        "p90_net_bps": float(net.quantile(.90)) if len(net) else None,
        "fee_per_side_bps": fee_side,
    }


def replay(signals, source, config, horizon):
    sec = source.sec.to_numpy(np.int64)
    mid = source.mid.to_numpy(float)
    spread = source.spread_bps.to_numpy(float)
    bid_depth = source.bid_depth_10.to_numpy(float)
    ask_depth = source.ask_depth_10.to_numpy(float)
    ledger = []
    next_free_sec = -1
    for row in signals.sort_values("close_ms").itertuples(index=False):
        decision_sec = int(row.close_ms // 1000)
        if decision_sec < next_free_sec:
            continue
        entry_idx = int(np.searchsorted(sec, decision_sec, side="right"))
        if entry_idx >= len(sec):
            continue
        entry_delay = int(sec[entry_idx] - decision_sec)
        if entry_delay < 1 or entry_delay > MAX_ENTRY_DELAY_SEC:
            continue
        if not np.isfinite(mid[entry_idx]) or not np.isfinite(spread[entry_idx]):
            continue
        entry_mid = mid[entry_idx]
        entry_spread = spread[entry_idx]
        entry_bid = entry_mid * (1 - entry_spread / 20000)
        scheduled_exit_sec = int(sec[entry_idx] + horizon * 60)
        exit_idx = int(np.searchsorted(sec, scheduled_exit_sec, side="left"))
        if exit_idx >= len(sec) or int(sec[exit_idx] - scheduled_exit_sec) > MAX_EXIT_DELAY_SEC:
            continue
        exit_mid, exit_spread = mid[exit_idx], spread[exit_idx]
        if not np.isfinite(exit_mid) or not np.isfinite(exit_spread):
            continue
        exit_ask = exit_mid * (1 + exit_spread / 20000)
        gross = (entry_bid / exit_ask - 1) * 10000
        path_mid = mid[entry_idx:exit_idx + 1]
        path_sec = sec[entry_idx:exit_idx + 1]
        gaps = np.diff(path_sec)
        max_gap = int(gaps.max()) if len(gaps) else 0
        expected = int(path_sec[-1] - path_sec[0] + 1)
        ledger.append({
            "config": config, "horizon_min": horizon,
            "decision_ms": int(row.close_ms),
            "decision_date": pd.to_datetime(row.close_ms, unit="ms", utc=True).strftime("%Y-%m-%d"),
            "entry_sec": int(sec[entry_idx]), "exit_sec": int(sec[exit_idx]),
            "entry_delay_sec": entry_delay,
            "exit_delay_sec": int(sec[exit_idx] - scheduled_exit_sec),
            "entry_mid": entry_mid, "entry_bid": entry_bid,
            "exit_mid": exit_mid, "exit_ask": exit_ask,
            "entry_spread_bps": entry_spread, "exit_spread_bps": exit_spread,
            "gross_net_bps": gross,
            "mfe_mid_bps": float((entry_mid / np.nanmin(path_mid) - 1) * 10000),
            "mae_mid_bps": float((np.nanmax(path_mid) / entry_mid - 1) * 10000),
            "path_max_gap_sec": max_gap,
            "path_gaps_gt1s": int(np.sum(gaps > 1)),
            "path_coverage_pct": float(len(path_sec) / expected * 100) if expected else None,
            "entry_bid_depth10_native": float(bid_depth[entry_idx]),
            "exit_ask_depth10_native": float(ask_depth[exit_idx]),
        })
        next_free_sec = int(sec[exit_idx])
    return pd.DataFrame(ledger)


def main():
    for p in (PANEL, SOURCE):
        if not p.exists():
            raise FileNotFoundError(p)
    columns = [
        "close_ms", "5m_realized_vol_12_bars_bps", "5m_ret_48_bars_bps",
        "ti_5m_obv_z_50", "ti_5m_atr_7_bps",
    ]
    panel = pd.read_parquet(PANEL, columns=columns).dropna(subset=columns).copy()
    cutoff = pd.Timestamp("2026-10-21", tz="UTC").value // 1_000_000
    panel["split"] = np.where(panel.close_ms < cutoff, "development_oct01_20",
                              "later_period_previously_inspected_oct21_31")
    panel["candidate"] = (
        panel["5m_realized_vol_12_bars_bps"].between(VOL_Q25, VOL_Q75, inclusive="both")
        & (panel["5m_ret_48_bars_bps"] > RET4H_Q75)
    )
    panel["four_hour_up"] = panel["5m_ret_48_bars_bps"] > RET4H_Q75
    panel["obv_high"] = panel["ti_5m_obv_z_50"] > OBV_Z50_MEDIAN
    panel["atr_low"] = panel["ti_5m_atr_7_bps"] < ATR7_MEDIAN_BPS
    sets = {
        "candidate_baseline": panel[panel.candidate],
        "candidate_obv_high": panel[panel.candidate & panel.obv_high],
        "candidate_atr_low": panel[panel.candidate & panel.atr_low],
        "candidate_obv_high_and_atr_low": panel[panel.candidate & panel.obv_high & panel.atr_low],
        "four_hour_up_only_comparator": panel[panel.four_hour_up],
    }
    source = pd.read_parquet(SOURCE, columns=["sec", "mid", "spread_bps", "bid_depth_10", "ask_depth_10"])
    source = source.dropna(subset=["sec", "mid", "spread_bps"]).sort_values("sec").drop_duplicates("sec").reset_index(drop=True)
    if len(source) < 1000:
        raise ValueError("Unexpectedly small one-second source")
    ledgers = []
    signal_counts = []
    for name, signals in sets.items():
        signal_counts.append({"config": name, "eligible_signals": len(signals),
                              "development_signals": int((signals.split == "development_oct01_20").sum()),
                              "later_signals": int((signals.split != "development_oct01_20").sum())})
        for horizon in TIME_EXITS_MIN:
            result = replay(signals, source, name, horizon)
            if len(result):
                ledgers.append(result)
    if not ledgers:
        raise ValueError("No completed trades")
    trades = pd.concat(ledgers, ignore_index=True)
    trades["split"] = np.where(trades.decision_ms < cutoff, "development_oct01_20",
                               "later_period_previously_inspected_oct21_31")
    trades.to_csv(OUT / "trade_ledger.csv", index=False)
    pd.DataFrame(signal_counts).to_csv(OUT / "signal_counts.csv", index=False)
    summary = []
    for (config, horizon, split), group in trades.groupby(["config", "horizon_min", "split"]):
        for fee in FEE_PER_SIDE_SCENARIOS_BPS:
            summary.append({"config": config, "horizon_min": int(horizon), "split": split,
                            **metrics(group, fee)})
    pd.DataFrame(summary).to_csv(OUT / "replay_summary.csv", index=False)
    daily = []
    for (config, horizon, split, day), group in trades.groupby(["config", "horizon_min", "split", "decision_date"]):
        for fee in FEE_PER_SIDE_SCENARIOS_BPS:
            net = group.gross_net_bps - EXTRA_SLIPPAGE_STRESS_BPS - 2 * fee
            daily.append({"config": config, "horizon_min": int(horizon), "split": split,
                          "date": day, "fee_per_side_bps": fee, "trades": len(group),
                          "net_sum_bps": float(net.sum()), "net_mean_bps": float(net.mean())})
    pd.DataFrame(daily).to_csv(OUT / "daily_performance.csv", index=False)
    gaps = trades.groupby(["config", "horizon_min", "split"]).agg(
        trades=("entry_sec", "size"),
        trades_with_gap_gt1s=("path_gaps_gt1s", lambda x: int((x > 0).sum())),
        max_path_gap_sec=("path_max_gap_sec", "max"),
        median_path_coverage_pct=("path_coverage_pct", "median")
    ).reset_index()
    gaps.to_csv(OUT / "path_gap_audit.csv", index=False)
    meta = {
        "experiment": "EXP-0021 frozen indicator-filter non-overlapping short replay",
        "source": "EXP-0007 one-second joined market/book source",
        "panel": "EXP-0020 causal 5m panel with conventional technical indicators",
        "frozen_thresholds": {
            "1h_volatility_bps_q25": VOL_Q25, "1h_volatility_bps_q75": VOL_Q75,
            "4h_return_bps_q75": RET4H_Q75, "5m_obv_z_50_development_median": OBV_Z50_MEDIAN,
            "5m_atr_7_bps_development_median": ATR7_MEDIAN_BPS,
        },
        "rules": list(sets.keys()),
        "entry": "First observed one-second book snapshot strictly after completed 5m signal close; short at estimated bid",
        "exit": "Cover at estimated ask at 30/60/90/120/180 minute horizon",
        "positioning": "One position at a time per configuration; overlapping signals ignored until prior exit",
        "costs": "Observed spread crossing plus 2bps extra round-trip stress; fee sensitivity 0/1/2bps per side; funding excluded",
        "path": "One-second snapshots; path gaps and MFE/MAE reported; intrasecond event order unavailable",
        "limitations": "One month, one venue, later segment previously inspected, no funding/queue/partial-fill/order-impact model; static top-of-book not depth VWAP; no promotion",
    }
    (OUT / "metadata.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps({"panel_rows": len(panel), "source_rows": len(source),
                      "signals": signal_counts, "trade_rows": len(trades),
                      "configs": trades.config.value_counts().to_dict()}, indent=2), flush=True)


if __name__ == "__main__":
    main()
