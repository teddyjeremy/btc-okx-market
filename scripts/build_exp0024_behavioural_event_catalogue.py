#!/usr/bin/env python3
"""EXP-0024 first independent full-market behavioural event catalogue.

Definitions use only completed 5m bars and lagged references. Forward outcomes
are attached after event creation and are never used to define an event.
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd

IN = Path("input/btc_5m_full_market_time_panel.parquet")
OUT = Path("research-output/exp0024-event-catalogue")
HORIZONS = (5, 15, 30, 60, 180)
SPLIT_MS = int(pd.Timestamp("2026-10-21T00:00:00Z").value // 1_000_000)


def qlag(s: pd.Series, q: float, window: int = 288, min_periods: int = 96) -> pd.Series:
    return s.shift(1).rolling(window, min_periods=min_periods).quantile(q)


def add_event(rows, x, idx, family, direction, reference, level, severity, details=None):
    r = x.iloc[idx]
    item = {
        "trigger_index": int(idx), "trigger_close_ms": int(r.close_ms),
        "trigger_utc": pd.to_datetime(int(r.close_ms), unit="ms", utc=True).isoformat(),
        "event_family": family, "trade_direction": direction,
        "reference": reference, "reference_price": float(level) if pd.notna(level) else np.nan,
        "severity": float(severity) if pd.notna(severity) else np.nan,
        "open": float(r.open), "high": float(r.high), "low": float(r.low), "close": float(r.close),
        "spread_bps": float(r.spread_bps) if pd.notna(r.get("spread_bps", np.nan)) else np.nan,
        "signed_flow": float(r.signed_flow) if pd.notna(r.get("signed_flow", np.nan)) else np.nan,
        "total_flow": float(r.total_flow) if pd.notna(r.get("total_flow", np.nan)) else np.nan,
        "trade_count": float(r.trade_count) if pd.notna(r.get("trade_count", np.nan)) else np.nan,
        "utc_date": pd.to_datetime(int(r.close_ms), unit="ms", utc=True).strftime("%Y-%m-%d"),
        "split": "development_oct01_20" if int(r.close_ms) < SPLIT_MS else "later_period_previously_inspected_oct21_31",
    }
    if details:
        item.update(details)
    # Attach causal context measured at the trigger close.
    for c in (
        "5m_ret_6_bars_bps", "5m_ret_12_bars_bps", "5m_ret_48_bars_bps",
        "5m_realized_vol_12_bars_bps", "5m_rsi_14", "5m_atr_14_bps",
        "5m_flow_imbalance_3_bars", "5m_flow_imbalance_6_bars",
        "5m_book_imbalance_5_avg", "5m_book_imbalance_10_avg",
        "5m_ask_depth_10_avg_change_1_bars", "5m_bid_depth_10_avg_change_1_bars",
        "oi_1h_oi_contracts_pct_change_1", "oi_1h_oi_usd_pct_change_1",
        "ls_accounts_1h_long_short_account_ratio",
        "top_positions_1h_top_trader_long_short_position_ratio",
        "positioning_top_vs_all_accounts_1h", "mark_index_mark_index_premium_bps",
        "vp_1h_normal_poc_distance_bps", "vp_1h_normal_vah_distance_bps",
        "vp_1h_normal_val_distance_bps", "vp_1h_normal_delta_ratio",
        "vp_4h_normal_poc_distance_bps", "vp_4h_normal_vah_distance_bps",
        "vp_4h_normal_val_distance_bps", "vp_4h_normal_delta_ratio",
    ):
        if c in x.columns:
            item[c] = r[c]
    rows.append(item)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if not IN.exists():
        raise FileNotFoundError(IN)
    x = pd.read_parquet(IN).sort_values("close_ms").reset_index(drop=True)
    required = {"close_ms", "open", "high", "low", "close", "signed_flow", "total_flow", "trade_count"}
    missing = sorted(required - set(x.columns))
    if missing:
        raise ValueError(f"Missing required panel columns: {missing}")
    if x.close_ms.duplicated().any():
        raise ValueError("Duplicate 5m close timestamps")
    # Never bridge gaps when constructing prior extremes or rolling thresholds.
    x["segment"] = (x.close_ms.diff().fillna(300_000).ne(300_000)).cumsum()
    rows = []

    # A. Sweeps/reclaims. Each reference is calculated strictly before the current bar.
    for window, label in ((48, "prior_4h"), (288, "prior_24h")):
        g = x.groupby("segment", sort=False)
        ph = g.high.transform(lambda s: s.shift(1).rolling(window, min_periods=window).max())
        pl = g.low.transform(lambda s: s.shift(1).rolling(window, min_periods=window).min())
        for i in range(len(x)):
            r = x.iloc[i]
            if pd.notna(pl.iloc[i]) and r.low < pl.iloc[i] and r.close > pl.iloc[i]:
                depth = (pl.iloc[i] / r.low - 1) * 10000
                reclaim = (r.close / pl.iloc[i] - 1) * 10000
                add_event(rows,x,i,"sweep_reclaim_low","long",label+"_low",pl.iloc[i],depth,
                          {"penetration_bps":depth,"reclaim_close_bps":reclaim})
            if pd.notna(ph.iloc[i]) and r.high > ph.iloc[i] and r.close < ph.iloc[i]:
                depth = (r.high / ph.iloc[i] - 1) * 10000
                reclaim = (ph.iloc[i] / r.close - 1) * 10000
                add_event(rows,x,i,"sweep_reclaim_high","short",label+"_high",ph.iloc[i],depth,
                          {"penetration_bps":depth,"reclaim_close_bps":reclaim})

    # Prior completed UTC session extremes (previous UTC date only).
    x["_date"] = pd.to_datetime(x.close_ms, unit="ms", utc=True).dt.strftime("%Y-%m-%d")
    daily = x.groupby("_date").agg(session_high=("high","max"),session_low=("low","min"))
    daily["prior_session_high"] = daily.session_high.shift(1)
    daily["prior_session_low"] = daily.session_low.shift(1)
    x = x.join(daily[["prior_session_high","prior_session_low"]], on="_date")
    for i,r in x.iterrows():
        if pd.notna(r.prior_session_low) and r.low < r.prior_session_low and r.close > r.prior_session_low:
            add_event(rows,x,i,"sweep_reclaim_low","long","prior_utc_session_low",r.prior_session_low,
                      (r.prior_session_low/r.low-1)*10000)
        if pd.notna(r.prior_session_high) and r.high > r.prior_session_high and r.close < r.prior_session_high:
            add_event(rows,x,i,"sweep_reclaim_high","short","prior_utc_session_high",r.prior_session_high,
                      (r.high/r.prior_session_high-1)*10000)

    # B. Failed breakout/breakdown: freeze the breakout reference at the first close outside.
    for direction, side, ref_col, family in (
        ("short","above","prior_24h_high","failed_breakout"),
        ("long","below","prior_24h_low","failed_breakdown"),
    ):
        prior = (x.groupby("segment").high.transform(lambda s:s.shift(1).rolling(288,min_periods=288).max())
                 if side=="above" else
                 x.groupby("segment").low.transform(lambda s:s.shift(1).rolling(288,min_periods=288).min()))
        active_level = np.nan; start_idx = None; max_excursion = 0.0
        active_segment = None
        for i,r in x.iterrows():
            if active_segment is None or int(r.segment) != active_segment:
                active_level = np.nan; start_idx = None; max_excursion = 0.0
                active_segment = int(r.segment)
            if start_idx is None:
                level = prior.iloc[i]
                if pd.notna(level) and ((r.close > level) if side=="above" else (r.close < level)):
                    active_level=float(level); start_idx=i
                    max_excursion=abs((r.close/active_level-1)*10000)
            else:
                excursion=abs((r.close/active_level-1)*10000)
                max_excursion=max(max_excursion,excursion)
                reclaimed = (r.close <= active_level) if side=="above" else (r.close >= active_level)
                if reclaimed:
                    add_event(rows,x,i,family,direction,ref_col,active_level,max_excursion,
                              {"bars_outside":i-start_idx,"max_excursion_bps":max_excursion,
                               "breakout_start_ms":int(x.iloc[start_idx].close_ms)})
                    active_level=np.nan; start_idx=None; max_excursion=0.0

    # C. Profile level crosses/reclaims. Reference is the previous completed profile row.
    for w in ("1h","4h","24h","session"):
        vah=f"vp_{w}_normal_vah_price"; val=f"vp_{w}_normal_val_price"
        if vah not in x or val not in x: continue
        pvah=x.groupby("segment")[vah].shift(1); pval=x.groupby("segment")[val].shift(1)
        prev=x.groupby("segment").close.shift(1)
        defs=(
            ("profile_cross_above_vah","long",(x.close>pvah)&(prev<=pvah),pvah),
            ("profile_cross_below_val","short",(x.close<pval)&(prev>=pval),pval),
            ("profile_reclaim_below_vah","short",(prev>pvah)&(x.close<=pvah),pvah),
            ("profile_reclaim_above_val","long",(prev<pval)&(x.close>=pval),pval),
        )
        for family,direction,mask,level_series in defs:
            for i in np.flatnonzero(mask.fillna(False).to_numpy()):
                level=level_series.iloc[i]
                if pd.notna(level):
                    add_event(rows,x,int(i),family,direction,f"{w}_{'vah' if 'vah' in family else 'val'}",
                              level,abs((x.close.iloc[i]/level-1)*10000))

    # D. Aggressive effort vs price result. Thresholds use only the preceding 288 bars.
    x["directional_progress_bps"] = np.sign(x.signed_flow) * np.log(x.close/x.open) * 10000
    effort=x.signed_flow.abs()
    effort_q90=x.groupby("segment").signed_flow.transform(lambda z: qlag(z.abs(),.90))
    progress_q25=x.groupby("segment").directional_progress_bps.transform(lambda z: qlag(z,.25))
    mask=(effort>effort_q90)&(x.directional_progress_bps<progress_q25)&(x.signed_flow!=0)
    for i in np.flatnonzero(mask.fillna(False).to_numpy()):
        r=x.iloc[i]
        direction="short" if r.signed_flow>0 else "long"
        add_event(rows,x,int(i),"aggressive_effort_low_progress",direction,
                  "5m_aggressor_effort_vs_price_result",r.close,effort.iloc[i],
                  {"directional_progress_bps":r.directional_progress_bps,
                   "effort_q90_prior":effort_q90.iloc[i],"progress_q25_prior":progress_q25.iloc[i]})

    # E. Near-touch depth withdrawal/replenishment; historical thresholds only.
    for book_side, depth_col, direction_withdraw, direction_replenish in (
        ("ask","ask_depth_10_avg","long","short"),
        ("bid","bid_depth_10_avg","short","long"),
    ):
        change=x.groupby("segment")[depth_col].pct_change()*100
        temp=x.assign(_change=change)
        q10=temp.groupby("segment")["_change"].transform(lambda z: qlag(z,.10))
        q90=temp.groupby("segment")._change.transform(lambda z: qlag(z,.90))
        for i in np.flatnonzero((change<q10).fillna(False).to_numpy()):
            add_event(rows,x,int(i),f"{book_side}_liquidity_withdrawal",direction_withdraw,
                      f"{book_side}_top10_depth_change",x.close.iloc[i],abs(change.iloc[i]),
                      {"depth_change_pct":change.iloc[i],"historical_q10":q10.iloc[i]})
        for i in np.flatnonzero((change>q90).fillna(False).to_numpy()):
            add_event(rows,x,int(i),f"{book_side}_liquidity_replenishment",direction_replenish,
                      f"{book_side}_top10_depth_change",x.close.iloc[i],abs(change.iloc[i]),
                      {"depth_change_pct":change.iloc[i],"historical_q90":q90.iloc[i]})

    # F. Price/OI quadrants and aggregate positioning divergence.
    # These are observed states, not claims about trader identity or intent.
    price_col = "5m_ret_12_bars_bps"
    oi_col = "oi_1h_oi_contracts_pct_change_1"
    if price_col in x.columns and oi_col in x.columns:
        pr = pd.to_numeric(x[price_col], errors="coerce")
        oi = pd.to_numeric(x[oi_col], errors="coerce")
        states = [
            ("price_down_oi_up", (pr < 0) & (oi > 0)),
            ("price_up_oi_up", (pr > 0) & (oi > 0)),
            ("price_down_oi_down", (pr < 0) & (oi < 0)),
            ("price_up_oi_down", (pr > 0) & (oi < 0)),
        ]
        for state_name, state_mask in states:
            for i in np.flatnonzero(state_mask.fillna(False).to_numpy()):
                for direction in ("long", "short"):
                    add_event(rows,x,int(i),"price_oi_state_"+state_name,direction,
                              "completed_1h_price_and_oi_state",x.close.iloc[i],abs(float(oi.iloc[i])),
                              {"price_return_1h_bps":float(pr.iloc[i]),"oi_contracts_pct_change_1h":float(oi.iloc[i])})

    all_ratio = "ls_accounts_1h_long_short_account_ratio"
    top_ratio = "top_positions_1h_top_trader_long_short_position_ratio"
    if all_ratio in x.columns and top_ratio in x.columns:
        ar = pd.to_numeric(x[all_ratio], errors="coerce")
        tr = pd.to_numeric(x[top_ratio], errors="coerce")
        divergence_defs = [
            ("crowd_long_top_position_short", (ar > 1) & (tr < 1)),
            ("crowd_short_top_position_long", (ar < 1) & (tr > 1)),
        ]
        for state_name, state_mask in divergence_defs:
            for i in np.flatnonzero(state_mask.fillna(False).to_numpy()):
                for direction in ("long", "short"):
                    add_event(rows,x,int(i),"aggregate_positioning_"+state_name,direction,
                              "all_account_vs_top_trader_position_ratio",x.close.iloc[i],
                              abs(float(ar.iloc[i]-tr.iloc[i])),
                              {"all_account_long_short_ratio":float(ar.iloc[i]),
                               "top_trader_position_ratio":float(tr.iloc[i])})

    if not rows:
        raise ValueError("No event rows generated; check input schema and definitions")
    events=pd.DataFrame(rows).sort_values(["trigger_close_ms","event_family","trade_direction"]).reset_index(drop=True)
    # De-duplicate consecutive same-family/same-direction/same-reference triggers within 3 bars.
    events["reference_key"]=events.reference.astype(str)
    events["episode_group"]=events.groupby(["event_family","trade_direction","reference_key"]).trigger_index.diff().gt(3).groupby(
        [events.event_family,events.trade_direction,events.reference_key]).cumsum()
    events["episode_id"]=(events.event_family+"|"+events.trade_direction+"|"+events.reference_key+"|"+
                          events.episode_group.astype(str))
    episodes=(events.groupby("episode_id",as_index=False).agg(
        trigger_close_ms=("trigger_close_ms","first"),trigger_utc=("trigger_utc","first"),
        event_family=("event_family","first"),trade_direction=("trade_direction","first"),
        reference=("reference","first"),reference_price=("reference_price","first"),
        raw_trigger_count=("trigger_index","size"),severity=("severity","max"),
        utc_date=("utc_date","first"),split=("split","first")))
    # Use first trigger as entry decision; attach forward executable-midpoint stress outcomes by direction.
    idx_map=x.set_index("close_ms")
    episode_rows=[]
    for _,e in episodes.iterrows():
        source=events[events.episode_id==e.episode_id].iloc[0]
        z=e.to_dict()
        z.update({k:v for k,v in source.items() if k not in z and k not in ("trigger_index","episode_id","reference_key")})
        for h in HORIZONS:
            col=f"{e.trade_direction}_exec_plus_2bps_stress_{h}m_bps"
            z[f"forward_{h}m_net_bps"]=idx_map.loc[int(e.trigger_close_ms),col] if col in idx_map.columns else np.nan
            mfe=f"{e.trade_direction}_mfe_{h}m_bps"; mae=f"{e.trade_direction}_mae_{h}m_bps"
            z[f"mfe_{h}m_bps"]=idx_map.loc[int(e.trigger_close_ms),mfe] if mfe in idx_map.columns else np.nan
            z[f"mae_{h}m_bps"]=idx_map.loc[int(e.trigger_close_ms),mae] if mae in idx_map.columns else np.nan
        episode_rows.append(z)
    out=pd.DataFrame(episode_rows)
    out.to_csv(OUT/"behavioural_event_episodes.csv",index=False)
    events.to_csv(OUT/"raw_event_triggers.csv",index=False)

    summary=[]
    for (fam,direction,split),g in out.groupby(["event_family","trade_direction","split"]):
        for h in HORIZONS:
            y=pd.to_numeric(g[f"forward_{h}m_net_bps"],errors="coerce").dropna()
            summary.append({"event_family":fam,"trade_direction":direction,"split":split,
                            "horizon_min":h,"episodes":len(g),"valid_outcomes":len(y),
                            "active_dates":g.loc[y.index,"utc_date"].nunique() if len(y) else 0,
                            "mean_net_bps":y.mean() if len(y) else np.nan,
                            "median_net_bps":y.median() if len(y) else np.nan,
                            "win_rate_pct":(y>0).mean()*100 if len(y) else np.nan,
                            "p10_net_bps":y.quantile(.10) if len(y) else np.nan,
                            "p90_net_bps":y.quantile(.90) if len(y) else np.nan})
    pd.DataFrame(summary).to_csv(OUT/"event_episode_outcome_summary.csv",index=False)
    metadata={
        "experiment":"EXP-0024 first independent full-market behavioural event catalogue",
        "input":str(IN),"panel_rows":len(x),"raw_event_triggers":len(events),
        "deduplicated_episodes":len(out),"event_families":sorted(out.event_family.unique().tolist()),
        "definitions":"Prior extremes and rolling thresholds use completed bars strictly before the trigger. Profile crossings use the previous completed profile row. Failed breakouts freeze the level at the initial close outside.",
        "split":"October 1-20 development; October 21-31 previously inspected diagnostic segment, not untouched holdout.",
        "outcomes":"Forward 1m/5m/15m/30m/60m/180m panel outcomes include observed spread approximation plus 2bps extra stress. These are overlapping event outcomes, not a non-overlapping trade replay.",
        "limitations":["No exact liquidation or participant identity feed.",
                        "Order-book depth changes are coarse 5m averages and do not distinguish exact cancellations from consumption.",
                        "Effort/result is a proxy based on aggregate signed trade quantity and 5m price progress.",
                        "No dynamic stop/target or full 1m path replay in this first catalogue.",
                        "Multiple event families may describe the same market episode; use cross-family episode overlap before selecting candidates.",
                        "October later segment previously inspected; new dates required for validation.",
                        "Native contract quantities are not converted to BTC/USD."]}
    (OUT/"metadata.json").write_text(json.dumps(metadata,indent=2))
    print(json.dumps(metadata,indent=2),flush=True)


if __name__=="__main__":
    main()
