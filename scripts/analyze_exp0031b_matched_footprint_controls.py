#!/usr/bin/env python3
"""EXP-0031B: matched controls for de-duplicated participant/regime events.

All matching variables are lagged one completed 5m bar. Event-defining flow,
hourly OI/positioning and forward outcomes are never used to select controls.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd

PANEL = Path("input/btc_5m_full_market_time_panel.parquet")
STATE = Path("input/bar_state_catalogue.parquet")
OUT = Path("research-output/exp0031b-matched-footprint-controls")
LABELS = [
    "footprint_forced_flow_candidate",
    "footprint_price_down_oi_up",
    "regime_failed_upside_breakout",
    "footprint_aggressive_flow_low_progress",
    "footprint_top_trader_accounts_vs_all_accounts_divergence",
    "footprint_top_trader_positions_vs_top_accounts_divergence",
    "footprint_all_accounts_long_top_positions_short",
]
HORIZONS = (15, 30, 60, 180)
DIRECTIONS = ("long", "short")
PRE_FEATURES = [
    "pre_vol12", "pre_spread", "pre_bid10", "pre_ask10",
    "pre_ret6", "pre_ret12", "pre_atr14", "pre_range24", "pre_ema21",
]
SOURCE_FEATURES = {
    "pre_vol12": "5m_realized_vol_12_bars_bps",
    "pre_spread": "spread_bps",
    "pre_bid10": "bid_depth_10_avg",
    "pre_ask10": "ask_depth_10_avg",
    "pre_ret6": "5m_ret_6_bars_bps",
    "pre_ret12": "5m_ret_12_bars_bps",
    "pre_atr14": "5m_atr_14_bps",
    "pre_range24": "5m_range_position_24",
    "pre_ema21": "5m_ema_21_dist_bps",
}

def bootstrap_daily(values, seed, n=5000):
    d = pd.Series(values).dropna().to_numpy(float)
    if len(d) < 2:
        return [None, None]
    rng = np.random.default_rng(seed)
    draws = np.empty(n)
    for i in range(n):
        draws[i] = rng.choice(d, size=len(d), replace=True).mean()
    return [float(np.quantile(draws, .025)), float(np.quantile(draws, .975))]

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    panel = pd.read_parquet(PANEL).sort_values("close_ms").reset_index(drop=True)
    state = pd.read_parquet(STATE).sort_values("close_ms").reset_index(drop=True)
    if panel.close_ms.duplicated().any() or state.close_ms.duplicated().any():
        raise RuntimeError("Duplicate close_ms in input")
    x = panel.merge(state, on="close_ms", how="inner", suffixes=("", "_state"), validate="one_to_one")
    if len(x) != len(state):
        raise RuntimeError(f"Panel/state join lost rows: panel={len(panel)} state={len(state)} joined={len(x)}")
    x["utc"] = pd.to_datetime(x.close_ms, unit="ms", utc=True)
    x["utc_date"] = x.utc.dt.strftime("%Y-%m-%d")
    x["split"] = np.where(x.close_ms < int(pd.Timestamp("2026-10-21",tz="UTC").timestamp()*1000),
                          "oct01_20_development","oct21_31_previously_inspected")
    x["half_hour"] = x.utc.dt.hour * 2 + (x.utc.dt.minute >= 30).astype(int)
    x["segment"] = x.close_ms.diff().fillna(300000).ne(300000).cumsum()
    for out_col, src_col in SOURCE_FEATURES.items():
        if src_col not in x.columns:
            raise RuntimeError(f"Missing pre-event matching feature {src_col}")
        x[out_col] = x.groupby("segment")[src_col].shift(1)
    # Diagnostic participant context is descriptive only and is not used for matching.
    sf = pd.to_numeric(x.get("signed_flow"), errors="coerce")
    prog = pd.to_numeric(x.get("directional_progress_bps"), errors="coerce")
    x["aggressor_side"] = np.where(sf > 0, "buyer_aggression", np.where(sf < 0, "seller_aggression", "unknown"))
    x["progress_alignment"] = np.where(prog > 0, "price_progress_with_aggressor",
                                np.where(prog <= 0, "little_or_opposing_progress", "unknown"))
    ask_change = pd.to_numeric(x.get("5m_ask_depth_10_avg_change_1_bars"), errors="coerce")
    bid_change = pd.to_numeric(x.get("5m_bid_depth_10_avg_change_1_bars"), errors="coerce")
    x["opposing_depth_change_pct"] = np.where(sf > 0, ask_change, np.where(sf < 0, bid_change, np.nan))
    x["opposing_depth_replenishment_proxy"] = x.opposing_depth_change_pct > 0

    # A single event bar can match at most three controls from its same UTC
    # date and half-hour bucket. Require a 10m time separation to reduce
    # immediate event/control contamination.
    rows = []
    skipped = []
    for label in LABELS:
        if label not in x.columns:
            skipped.append({"label": label, "reason": "label_missing"})
            continue
        events = x[x[label].fillna(False)].copy()
        for e in events.itertuples(index=False):
            event_ms = int(e.close_ms)
            candidates = x[(x.utc_date == e.utc_date) & (x.half_hour == e.half_hour)
                           & (~x[label].fillna(False))
                           & ((x.close_ms - event_ms).abs() >= 600000)].copy()
            candidates = candidates.dropna(subset=PRE_FEATURES)
            ev = pd.Series({f: getattr(e, f) for f in PRE_FEATURES}, dtype=float)
            if candidates.empty or ev.isna().any():
                skipped.append({"label":label,"event_close_ms":event_ms,"reason":"no_prestate_control_support"})
                continue
            mat = candidates[PRE_FEATURES].astype(float)
            joined = pd.concat([ev.to_frame().T, mat], ignore_index=True)
            med = joined.median(axis=0)
            scale = (1.4826 * (joined - med).abs().median(axis=0)).replace(0, np.nan)
            scale = scale.fillna(joined.std(axis=0)).replace(0, 1).fillna(1)
            dist = (((mat - ev) / scale) ** 2).mean(axis=1).pow(.5)
            candidates["match_distance"] = dist
            selected = candidates.sort_values(["match_distance","close_ms"]).head(3)
            if selected.empty:
                skipped.append({"label":label,"event_close_ms":event_ms,"reason":"no_selected_controls"})
                continue
            event_id = f"{label}|{event_ms}"
            for direction in DIRECTIONS:
                for h in HORIZONS:
                    col=f"{direction}_exec_plus_2bps_stress_{h}m_bps"
                    event_y=pd.to_numeric(pd.Series([getattr(e,col,None)]),errors="coerce").iloc[0]
                    if pd.isna(event_y):
                        continue
                    cy=pd.to_numeric(selected[col],errors="coerce").dropna()
                    if cy.empty:
                        continue
                    rows.append({
                        "event_id":event_id,"label":label,"direction":direction,"horizon_min":h,
                        "split":e.split,"utc_date":e.utc_date,"event_close_ms":event_ms,
                        "aggressor_side":e.aggressor_side,"progress_alignment":e.progress_alignment,
                        "opposing_depth_replenishment_proxy":bool(e.opposing_depth_replenishment_proxy),
                        "event_spread_crossed_plus_2bps_stress_bps":float(event_y),
                        "control_mean_spread_crossed_plus_2bps_stress_bps":float(cy.mean()),
                        "event_minus_control_bps":float(event_y-cy.mean()),
                        "n_controls":int(len(cy)),
                        "mean_match_distance":float(selected.match_distance.mean()),
                        "control_close_ms":";".join(str(int(v)) for v in selected.close_ms.tolist()),
                    })
    pairs = pd.DataFrame(rows)
    if pairs.empty:
        raise RuntimeError("No matched event/control outcomes produced")
    pairs.to_csv(OUT/"matched_event_control_outcomes.csv",index=False)
    pd.DataFrame(skipped).to_csv(OUT/"skipped_event_audit.csv",index=False)

    summaries=[]
    group_cols=["label","direction","horizon_min","split","aggressor_side","progress_alignment","opposing_depth_replenishment_proxy"]
    for key,g in pairs.groupby(group_cols,dropna=False):
        day=g.groupby("utc_date").event_minus_control_bps.mean()
        summaries.append({
            **dict(zip(group_cols,key)),
            "matched_event_rows":int(g.event_id.nunique()),
            "paired_outcome_rows":int(len(g)),
            "active_dates":int(g.utc_date.nunique()),
            "mean_event_stress_bps":float(g.event_spread_crossed_plus_2bps_stress_bps.mean()),
            "mean_control_stress_bps":float(g.control_mean_spread_crossed_plus_2bps_stress_bps.mean()),
            "mean_event_minus_control_bps":float(g.event_minus_control_bps.mean()),
            "median_event_minus_control_bps":float(g.event_minus_control_bps.median()),
            "event_win_rate_pct":float((g.event_spread_crossed_plus_2bps_stress_bps>0).mean()*100),
            "daily_cluster_ci95":bootstrap_daily(day.to_numpy(),seed=31031+len(summaries)),
            "mean_controls_per_event":float(g.n_controls.mean()),
        })
    pd.DataFrame(summaries).to_csv(OUT/"matched_summary_by_flow_stratum.csv",index=False)

    # Non-overlap sensitivity: keep at most one event per label per 180 minutes,
    # then summarize the already-created matched pairs for those event IDs.
    selected_ids=set()
    for label in LABELS:
        if label not in x: continue
        ev=x[x[label].fillna(False)].sort_values("close_ms")
        last=-10**18
        for r in ev.itertuples(index=False):
            if int(r.close_ms)-last >= 180*60*1000:
                selected_ids.add(f"{label}|{int(r.close_ms)}")
                last=int(r.close_ms)
    non=pairs[pairs.event_id.isin(selected_ids)]
    non.to_csv(OUT/"nonoverlap_180m_matched_outcomes.csv",index=False)
    non_summary=[]
    for key,g in non.groupby(group_cols,dropna=False):
        day=g.groupby("utc_date").event_minus_control_bps.mean()
        non_summary.append({
            **dict(zip(group_cols,key)),
            "matched_event_rows":int(g.event_id.nunique()),
            "paired_outcome_rows":int(len(g)),
            "active_dates":int(g.utc_date.nunique()),
            "mean_event_stress_bps":float(g.event_spread_crossed_plus_2bps_stress_bps.mean()),
            "mean_control_stress_bps":float(g.control_mean_spread_crossed_plus_2bps_stress_bps.mean()),
            "mean_event_minus_control_bps":float(g.event_minus_control_bps.mean()),
            "median_event_minus_control_bps":float(g.event_minus_control_bps.median()),
            "daily_cluster_ci95":bootstrap_daily(day.to_numpy(),seed=32032+len(non_summary)),
        })
    pd.DataFrame(non_summary).to_csv(OUT/"nonoverlap_180m_summary.csv",index=False)
    meta={
        "experiment":"EXP-0031B matched-control test of de-duplicated participant/regime events",
        "input_panel_rows":int(len(panel)),"joined_state_rows":int(len(x)),
        "labels_tested":LABELS,"matched_outcome_rows":int(len(pairs)),
        "unique_matched_events":int(pairs.event_id.nunique()),
        "skipped_event_rows":int(len(skipped)),
        "matching":"Same UTC date and half-hour bucket; up to 3 nearest controls; minimum 10-minute time separation.",
        "pre_event_features":SOURCE_FEATURES,
        "causality":"All match features are shifted by one completed 5m bar. Event-defining flow/OI/positioning and future outcomes are not used in matching.",
        "outcomes":"EXP-0014 spread-crossed +2bps stress returns; not actual fills and exclude account fees/funding.",
        "uncertainty":"Daily UTC block bootstrap; October 21-31 was previously inspected and is not a pristine holdout.",
        "nonoverlap":"Greedy one-event-per-label per 180-minute interval sensitivity is included.",
        "limitations":["Control bars can be reused across events; uncertainty is clustered by UTC day.",
          "Matching is local to the same date/half-hour and can fail when candidate support is thin.",
          "The underlying hourly OI/positioning values are lagged and held across 5m bars; event labels are de-duplicated to at most one bar per UTC hour.",
          "No fees, funding cashflows, queue priority, partial fills, depth-walk impact or latency in these forward outcome estimates.",
          "No identity-level institutional or liquidation data; all participant roles remain hypotheses."]
    }
    (OUT/"metadata.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps(meta,indent=2),flush=True)

if __name__=="__main__":
    main()
