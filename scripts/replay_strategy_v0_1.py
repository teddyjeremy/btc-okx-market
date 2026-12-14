from __future__ import annotations

import argparse
import json
from pathlib import Path
from datetime import datetime, timezone

import duckdb
import numpy as np
import pandas as pd

ROOT = Path("research-output/strategy-v0-1")
SOURCE = Path("q3-source/q3_joined.parquet")
ROOT.mkdir(parents=True, exist_ok=True)

def utc_ts(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())

def load_data(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Missing source file: {path}")
    con = duckdb.connect()
    df = con.execute("""
        SELECT sec::BIGINT AS sec, mid::DOUBLE AS mid,
               signed_flow::DOUBLE AS signed_flow,
               flow_state, spread_bps::DOUBLE AS spread_bps
        FROM read_parquet(?)
        ORDER BY sec
    """, [str(path)]).fetchdf()
    con.close()
    df = df.drop_duplicates("sec").sort_values("sec").reset_index(drop=True)
    return df

def simulate(df: pd.DataFrame, signal_name: str, side: str, hold_s: int,
             split: str) -> pd.DataFrame:
    sec = df.sec.to_numpy(dtype=np.int64)
    mid = df.mid.to_numpy(dtype=np.float64)
    flow = df.signed_flow.to_numpy(dtype=np.float64)
    spread = df.spread_bps.to_numpy(dtype=np.float64)
    state = df.flow_state.astype(str).to_numpy()

    if signal_name == "all_directional_flow":
        mask = flow != 0
    elif signal_name == "persistent_3s":
        mask = np.isin(state, ["persistent_not_escalating", "persistent_escalating"])
    elif signal_name == "persistent_escalating_3s":
        mask = state == "persistent_escalating"
    else:
        raise ValueError(signal_name)

    direction = np.sign(flow)
    if side == "long":
        mask &= direction > 0
    elif side == "short":
        mask &= direction < 0
    elif side != "both":
        raise ValueError(side)

    candidates = np.flatnonzero(mask)
    trades = []
    last_exit_sec = -1

    for i in candidates:
        signal_sec = int(sec[i])
        if signal_sec < last_exit_sec:
            continue
        entry_sec = signal_sec + 1
        exit_sec = entry_sec + hold_s
        ei = int(np.searchsorted(sec, entry_sec))
        xi = int(np.searchsorted(sec, exit_sec))
        if ei >= len(sec) or xi >= len(sec):
            continue
        if sec[ei] != entry_sec or sec[xi] != exit_sec:
            continue
        if not np.isfinite(mid[ei]) or not np.isfinite(mid[xi]) or mid[ei] <= 0 or mid[xi] <= 0:
            continue

        d = int(direction[i])
        gross = d * np.log(mid[xi] / mid[ei]) * 10000.0
        # Cross the observed spread at entry and exit. This is a spread-only
        # execution adjustment; fees and additional slippage are stress-tested separately.
        spread_cost = (spread[ei] + spread[xi]) / 2.0
        trades.append((signal_sec, entry_sec, exit_sec, d, mid[ei], mid[xi],
                       gross, spread_cost, signal_name, side, hold_s, split))
        last_exit_sec = exit_sec

    cols = ["signal_sec", "entry_sec", "exit_sec", "direction", "entry_mid",
            "exit_mid", "gross_bps", "roundtrip_spread_bps", "signal",
            "side_test", "hold_seconds", "split"]
    return pd.DataFrame(trades, columns=cols)

def summarize(trades: pd.DataFrame) -> list[dict]:
    if trades.empty:
        return []
    rows = []
    for extra_cost in [0.0, 0.5, 1.0, 2.0, 5.0]:
        net = trades.gross_bps - trades.roundtrip_spread_bps - extra_cost
        wins = net[net > 0]
        losses = net[net < 0]
        gross_profit = float(wins.sum())
        gross_loss = float(-losses.sum())
        equity = net.cumsum()
        peak = equity.cummax()
        max_dd = float((peak - equity).max()) if len(equity) else 0.0
        rows.append({
            "signal": str(trades.signal.iloc[0]),
            "side": str(trades.side_test.iloc[0]),
            "hold_seconds": int(trades.hold_seconds.iloc[0]),
            "split": str(trades.split.iloc[0]),
            "extra_roundtrip_cost_bps": extra_cost,
            "trades": int(len(net)),
            "win_rate_net": float((net > 0).mean()),
            "mean_gross_bps": float(trades.gross_bps.mean()),
            "median_gross_bps": float(trades.gross_bps.median()),
            "mean_roundtrip_spread_bps": float(trades.roundtrip_spread_bps.mean()),
            "mean_net_bps": float(net.mean()),
            "median_net_bps": float(net.median()),
            "average_win_bps": float(wins.mean()) if len(wins) else 0.0,
            "average_loss_bps": float(losses.mean()) if len(losses) else 0.0,
            "profit_factor_net": gross_profit / gross_loss if gross_loss > 0 else None,
            "max_drawdown_trade_bps": max_dd,
            "break_even_extra_cost_bps": float((trades.gross_bps - trades.roundtrip_spread_bps).mean()),
        })
    return rows

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default=str(SOURCE))
    args = parser.parse_args()
    df = load_data(Path(args.source))
    last_sec = int(df.sec.max())

    # Development window: Oct 1-20. Later validation window: Oct 21 through
    # the final second supported by the trade archive. Oct 31 after 15:59 UTC
    # contains no trades and is not treated as zero-flow evidence.
    windows = {
        "development_oct01_20": (utc_ts(2026, 10, 1), utc_ts(2026, 10, 21)),
        "later_period_validation_oct21_31_partial": (utc_ts(2026, 10, 21), last_sec + 1),
    }
    all_trades = []
    summaries = []
    for split, (start, end) in windows.items():
        part = df[(df.sec >= start) & (df.sec < end)].reset_index(drop=True)
        for signal in ["all_directional_flow", "persistent_3s", "persistent_escalating_3s"]:
            for side in ["both", "long", "short"]:
                for hold in [5, 10, 30, 60]:
                    trades = simulate(part, signal, side, hold, split)
                    if not trades.empty:
                        all_trades.append(trades)
                        summaries.extend(summarize(trades))

    trades_df = pd.concat(all_trades, ignore_index=True) if all_trades else pd.DataFrame()
    summary_df = pd.DataFrame(summaries)
    trades_path = ROOT / "time_exit_trade_replay.parquet"
    summary_path = ROOT / "time_exit_replay_summary.csv"
    if not trades_df.empty:
        trades_df.to_parquet(trades_path, index=False)
    summary_df.to_csv(summary_path, index=False)

    meta = {
        "source_run_id": 49125652559,
        "source_artifact": "btc-q3-price-acceleration-49125652559",
        "instrument": "OKX BTC-USDT-SWAP",
        "source": str(args.source),
        "rows": int(len(df)),
        "first_second": int(df.sec.min()),
        "last_second": last_sec,
        "method": "One-position-at-a-time replay per signal/side/holding-period configuration. Signal is evaluated at t; entry is next exact observed second t+1; time exit is at t+1+holding_seconds. Uses midpoint returns and charges observed half-spread at entry and exit. Additional round-trip costs of 0, 0.5, 1, 2 and 5 bps are sensitivity scenarios, not asserted OKX fee rates.",
        "signals": ["all_directional_flow", "persistent_3s", "persistent_escalating_3s"],
        "sides": ["both", "long", "short"],
        "holding_seconds": [5, 10, 30, 60],
        "limitations": [
            "This is a first-pass time-exit replay, not a complete order-level fill simulator.",
            "The one-second book/trade aggregation cannot sequence all trades and quote updates within each second.",
            "The Q3 signal definitions were developed using the October sample; the later-period split is chronological validation but is not a pristine untouched holdout.",
            "No stop loss, take profit, trailing stop, partial fills, market impact or actual account fee tier is modelled.",
            "October 31 trade coverage ends at 15:59:59.878 UTC; later hours are excluded."
        ]
    }
    (ROOT / "replay_metadata.json").write_text(json.dumps(meta, indent=2))
    print(f"REPLAY_ROWS={len(df)}")
    print(f"TRADE_ROWS={len(trades_df)}")
    print(f"SUMMARY_ROWS={len(summary_df)}")
    print(summary_df.to_string(index=False)[:24000])

if __name__ == "__main__":
    main()
