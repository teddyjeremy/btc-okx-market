#!/usr/bin/env python3
"""EXP-0031 causal regime and participant-role footprint catalogue.

Labels observable role-like footprints, not identities or intentions. All state
thresholds are based on past-only rolling distributions. Forward outcomes are
copied only after labels are formed and are never used to create labels.
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd

IN = Path("input/btc_5m_full_market_time_panel.parquet")
OUT = Path("research-output/exp0031-participant-regime-catalogue")
SPLIT_MS = int(pd.Timestamp("2026-10-21T00:00:00Z").value // 1_000_000)
HORIZONS = (5, 15, 30, 60, 180)

def past_q(s: pd.Series, q: float, window: int = 288, minimum: int = 96):
    return s.shift(1).rolling(window, min_periods=minimum).quantile(q)

def num(x, col):
    return pd.to_numeric(x[col], errors="coerce") if col in x.columns else pd.Series(np.nan, index=x.index)

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if not IN.exists():
        raise FileNotFoundError(IN)
    x = pd.read_parquet(IN).sort_values("close_ms").reset_index(drop=True)
    required = {"close_ms","open","high","low","close"}
    miss = sorted(required-set(x.columns))
    if miss: raise ValueError(f"Panel missing required columns: {miss}")
    if x.close_ms.duplicated().any(): raise ValueError("Duplicate close_ms")
    x["utc"] = pd.to_datetime(x.close_ms, unit="ms", utc=True)
    x["utc_date"] = x.utc.dt.strftime("%Y-%m-%d")
    x["split"] = np.where(x.close_ms < SPLIT_MS,"development_oct01_20","later_previously_inspected_oct21_31")
    x["segment"] = x.close_ms.diff().fillna(300000).ne(300000).cumsum()
    # Hourly OI/positioning values are held across 5m bars. Emit at most one
    # context event per UTC hour/continuous segment to avoid pseudo-replication.
    x["hourly_context_first_bar"] = x.groupby(["segment", x["utc"].dt.floor("h")]).cumcount().eq(0)

    # Causal price and flow measurements.
    ret6, ret12, ret48 = (num(x,f"5m_ret_{n}_bars_bps") for n in (6,12,48))
    vol12 = num(x,"5m_realized_vol_12_bars_bps")
    atr = num(x,"5m_atr_14_bps")
    flow = num(x,"signed_flow")
    total = num(x,"total_flow")
    count = num(x,"trade_count")
    x["flow_imbalance"] = flow / total.abs().replace(0,np.nan)
    x["directional_progress_bps"] = np.sign(flow) * np.log(num(x,"close")/num(x,"open")) * 10000
    x["flow_efficiency"] = x.directional_progress_bps / flow.abs().replace(0,np.nan)

    # Prior completed 24h range; no current-bar leakage.
    prior_high = x.groupby("segment").high.transform(lambda s:s.shift(1).rolling(288,min_periods=288).max())
    prior_low = x.groupby("segment").low.transform(lambda s:s.shift(1).rolling(288,min_periods=288).min())
    x["prior_24h_high"] = prior_high
    x["prior_24h_low"] = prior_low
    x["breakout_up"] = x.close > prior_high
    x["breakout_down"] = x.close < prior_low
    # Re-entry is labelled only on the bar that confirms return inside.
    x["failed_breakout_up"] = False
    x["failed_breakout_down"] = False
    for seg, g in x.groupby("segment",sort=False):
        idx=g.index
        above=False; below=False
        for i in idx:
            if not above and pd.notna(prior_high.iloc[i]) and x.close.iloc[i] > prior_high.iloc[i]: above=True
            elif above and pd.notna(prior_high.iloc[i]) and x.close.iloc[i] <= prior_high.iloc[i]:
                x.loc[i,"failed_breakout_up"]=True; above=False
            if not below and pd.notna(prior_low.iloc[i]) and x.close.iloc[i] < prior_low.iloc[i]: below=True
            elif below and pd.notna(prior_low.iloc[i]) and x.close.iloc[i] >= prior_low.iloc[i]:
                x.loc[i,"failed_breakout_down"]=True; below=False

    # Regime classification uses completed 5m returns and past-only volatility cutoffs.
    # Past-only volatility cutoffs; never use the current/future distribution.
    vol_hi = vol12.groupby(x.segment).transform(lambda s: past_q(s,.75))
    vol_lo = vol12.groupby(x.segment).transform(lambda s: past_q(s,.25))
    trend_strength = ret48.abs().groupby(x.segment).transform(lambda z: past_q(z,.75))
    x["regime_strong_up"] = (ret48 > trend_strength) & (ret12 > 0)
    x["regime_strong_down"] = (ret48 < -trend_strength) & (ret12 < 0)
    x["regime_range_compression"] = (vol12 <= vol_lo) & (ret12.abs() <= ret12.abs().groupby(x.segment).transform(lambda s: past_q(s,.50)))
    x["regime_high_volatility"] = vol12 >= vol_hi
    x["regime_upside_breakout"] = x.breakout_up
    x["regime_downside_breakdown"] = x.breakout_down
    x["regime_failed_upside_breakout"] = x.failed_breakout_up
    x["regime_failed_downside_breakdown"] = x.failed_breakout_down

    # Participant-role footprint proxies: explicit naming avoids false identity claims.
    effort_q = flow.abs().groupby(x.segment).transform(lambda s: past_q(s,.90))
    progress_q = x.directional_progress_bps.groupby(x.segment).transform(lambda s: past_q(s,.25))
    x["footprint_aggressive_large_flow"] = flow.abs() >= effort_q
    x["footprint_aggressive_flow_low_progress"] = (flow.abs() >= effort_q) & (x.directional_progress_bps <= progress_q)
    x["footprint_trend_following_context_up"] = (num(x,"5m_ema_9_dist_bps") > 0) & (num(x,"5m_ema_21_dist_bps") > 0) & (ret12 > 0)
    x["footprint_trend_following_context_down"] = (num(x,"5m_ema_9_dist_bps") < 0) & (num(x,"5m_ema_21_dist_bps") < 0) & (ret12 < 0)
    rsi=num(x,"5m_rsi_14")
    x["footprint_mean_reversion_attention_low_rsi"] = rsi <= 30
    x["footprint_mean_reversion_attention_high_rsi"] = rsi >= 70
    x["footprint_bid_depth_replenishment_proxy"] = num(x,"5m_bid_depth_10_avg_change_1_bars") > 0
    x["footprint_ask_depth_replenishment_proxy"] = num(x,"5m_ask_depth_10_avg_change_1_bars") > 0
    x["footprint_bid_depth_withdrawal_proxy"] = num(x,"5m_bid_depth_10_avg_change_1_bars") < 0
    x["footprint_ask_depth_withdrawal_proxy"] = num(x,"5m_ask_depth_10_avg_change_1_bars") < 0

    oi=num(x,"oi_1h_oi_contracts_pct_change_1")
    oi_usd=num(x,"oi_1h_oi_usd_pct_change_1")
    all_ratio=num(x,"ls_accounts_1h_long_short_account_ratio")
    top_acc=num(x,"top_accounts_1h_top_trader_long_short_account_ratio")
    top_pos=num(x,"top_positions_1h_top_trader_long_short_position_ratio")
    funding=num(x,"funding_rate")
    basis=num(x,"mark_index_mark_index_premium_bps")
    x["footprint_price_up_oi_up"]=(ret12>0)&(oi>0)&x["hourly_context_first_bar"]
    x["footprint_price_down_oi_up"]=(ret12<0)&(oi>0)&x["hourly_context_first_bar"]
    x["footprint_price_up_oi_down"]=(ret12>0)&(oi<0)&x["hourly_context_first_bar"]
    x["footprint_price_down_oi_down"]=(ret12<0)&(oi<0)&x["hourly_context_first_bar"]
    x["footprint_top_trader_accounts_vs_all_accounts_divergence"]=((top_acc>1)&(all_ratio<1) | (top_acc<1)&(all_ratio>1)) & x["hourly_context_first_bar"]
    x["footprint_top_trader_positions_vs_top_accounts_divergence"]=((top_pos>1)&(top_acc<1) | (top_pos<1)&(top_acc>1)) & x["hourly_context_first_bar"]
    x["footprint_all_accounts_long_top_positions_short"]=(all_ratio>1)&(top_pos<1)&x["hourly_context_first_bar"]
    x["footprint_all_accounts_short_top_positions_long"]=(all_ratio<1)&(top_pos>1)&x["hourly_context_first_bar"]
    # Forced-flow proxy deliberately requires several coincident footprints; still not liquidation proof.
    oi_drop = oi.groupby(x.segment).transform(lambda s: s <= past_q(s,.10))
    x["footprint_forced_flow_candidate"] = oi_drop & (flow.abs()>=effort_q) & (vol12>=vol_hi) & x["hourly_context_first_bar"]
    x["footprint_basis_dislocation"] = basis.abs() >= basis.abs().groupby(x.segment).transform(lambda s: past_q(s,.90))
    x["footprint_funding_extreme"] = funding.abs() >= funding.abs().groupby(x.segment).transform(lambda s: past_q(s,.90))

    # Output all rows and a long event table for each active label.
    labels=[c for c in x.columns if c.startswith("regime_") or c.startswith("footprint_")]
    diagnostic_cols = ["hourly_context_first_bar","5m_ret_6_bars_bps","5m_ret_12_bars_bps","5m_ret_48_bars_bps",
        "5m_realized_vol_12_bars_bps","5m_atr_14_bps","5m_rsi_14","signed_flow","total_flow","trade_count",
        "flow_imbalance","directional_progress_bps","flow_efficiency","oi_1h_oi_contracts_pct_change_1",
        "oi_1h_oi_usd_pct_change_1","ls_accounts_1h_long_short_account_ratio",
        "top_accounts_1h_top_trader_long_short_account_ratio",
        "top_positions_1h_top_trader_long_short_position_ratio","funding_rate",
        "mark_index_mark_index_premium_bps","5m_bid_depth_10_avg_change_1_bars",
        "5m_ask_depth_10_avg_change_1_bars","prior_24h_high","prior_24h_low"]
    diagnostic_cols = [c for c in diagnostic_cols if c in x.columns]
    output_cols = ["close_ms","utc","utc_date","split","open","high","low","close"] + diagnostic_cols + labels
    x[output_cols].to_parquet(OUT/"bar_state_catalogue.parquet",index=False)
    event_frames=[]
    for label in labels:
        g=x.loc[x[label].fillna(False),output_cols].copy()
        if g.empty: continue
        g["label"]=label
        event_frames.append(g)
    if event_frames:
        events=pd.concat(event_frames,ignore_index=True).sort_values(["close_ms","label"])
        events.to_csv(OUT/"regime_participant_events.csv",index=False)
    else:
        events=pd.DataFrame(columns=["close_ms","label"])
    # Outcome summaries use precomputed forward paths only after event labels are frozen.
    summaries=[]
    for label in labels:
        g=x.loc[x[label].fillna(False)]
        for direction in ("long","short"):
            for h in HORIZONS:
                col=f"{direction}_exec_plus_2bps_stress_{h}m_bps"
                if col not in x: continue
                y=pd.to_numeric(g[col],errors="coerce").dropna()
                summaries.append({"label":label,"direction":direction,"horizon_min":h,
                  "episodes":len(g),"valid_outcomes":len(y),"active_dates":g.loc[y.index,"utc_date"].nunique() if len(y) else 0,
                  "mean_spread_crossed_plus_2bps_stress_bps":y.mean() if len(y) else np.nan,"median_spread_crossed_plus_2bps_stress_bps":y.median() if len(y) else np.nan,
                  "win_rate_pct":(y>0).mean()*100 if len(y) else np.nan,"p10_spread_crossed_plus_2bps_stress_bps":y.quantile(.10) if len(y) else np.nan})
    pd.DataFrame(summaries).to_csv(OUT/"label_outcome_summary.csv",index=False)

    coverage={}
    for c in ["close_ms","oi_1h_oi_contracts_pct_change_1","ls_accounts_1h_long_short_account_ratio",
              "top_accounts_1h_top_trader_long_short_account_ratio",
              "top_positions_1h_top_trader_long_short_position_ratio","funding_rate","mark_index_mark_index_premium_bps"]:
        if c in x:
            s=x[c].dropna()
            source_rows = {"oi_1h_oi_contracts_pct_change_1":441,
                           "ls_accounts_1h_long_short_account_ratio":440,
                           "top_accounts_1h_top_trader_long_short_account_ratio":440,
                           "top_positions_1h_top_trader_long_short_position_ratio":440}.get(c)
            coverage[c]={"non_null_5m_panel_rows":int(s.size),"underlying_source_rows":source_rows,
                         "first_close_ms":int(x.loc[s.index,"close_ms"].min()) if len(s) else None,
                         "last_close_ms":int(x.loc[s.index,"close_ms"].max()) if len(s) else None}
    metadata={"experiment":"EXP-0031 causal market regime and participant-role footprint catalogue",
      "panel_rows":len(x),"first_close_utc":x.utc.min().isoformat(),"last_close_utc":x.utc.max().isoformat(),
      "unique_dates":int(x.utc_date.nunique()),"labels":labels,"label_counts":{c:int(x[c].fillna(False).sum()) for c in labels},
      "coverage":coverage,"split":"Oct1-20 development; Oct21-31 previously inspected diagnostic segment, not holdout",
      "causality":"Regime and participant labels use current completed 5m bar and past-only rolling thresholds. Forward outcome columns are not used to form labels. Hourly OI/positioning event labels are emitted at most once per UTC hour/continuous segment to avoid counting held hourly values as independent 5m events.",
      "participant_attribution":"Role-like footprints only; no private trader or institution identity is observable. Market-maker, large-flow, trend, mean-reversion, crowding, forced-flow and basis labels are proxies requiring corroboration.",
      "limitations":["OI/positioning hourly observations are partial and must not be interpreted intraminute or before coverage begins.",
      "No dedicated historical liquidation feed; forced-flow label is a proxy, not a liquidation observation.",
      "Order-book depth changes are coarse 5m panel measurements and cannot separate cancellations from executions.",
      "Account ratios are aggregate accounts/positions, not identity-level trader data.",
      "Outcome columns are spread-crossed estimates plus 2bps stress, not net returns; fees and funding are excluded.",
      "Outcome columns are overlapping forward paths, not a non-overlapping executable trade replay.",
      "No multiple-testing correction in this descriptive catalogue; use it for discovery only."]}
    (OUT/"coverage_and_definitions.json").write_text(json.dumps(metadata,indent=2))
    print(json.dumps(metadata,indent=2),flush=True)

if __name__=="__main__": main()
