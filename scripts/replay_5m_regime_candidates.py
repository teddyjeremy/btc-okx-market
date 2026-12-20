from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
from analyze_5m_strategy_discovery import (
    build_bars, add_features, add_multi_timeframe_features,
    DEV_START, DEV_END, VAL_END
)

SOURCE = Path("q3-source/q3_joined.parquet")
OUT = Path("research-output/5m-candidate-trade-replay")
OUT.mkdir(parents=True, exist_ok=True)
HORIZONS_MIN = [1, 5, 15, 30, 60, 180]
STOP_MULTS = [0.75, 1.0, 1.5]
TARGET_R = [1.0, 1.5, 2.0]
COSTS_BPS = [0.0, 0.5, 1.0, 2.0]

def add_regimes(df):
    dev = df[(df.bar_start >= DEV_START) & (df.bar_start < DEV_END) & df.eligible_bar]
    trend_cut = float(dev.htf_1h_trend_3period_bps.abs().quantile(.60))
    vol_lo = float(dev.htf_1h_volatility_8periods.quantile(.30))
    vol_hi = float(dev.htf_1h_volatility_8periods.quantile(.70))
    mom3_q60 = float(dev.momentum_3bars_bps.quantile(.60))
    mom3_q80 = float(dev.momentum_3bars_bps.quantile(.80))
    mom6_q20 = float(dev.momentum_6bars_bps.quantile(.20))
    mom6_q60 = float(dev.momentum_6bars_bps.quantile(.60))
    mom6_q80 = float(dev.momentum_6bars_bps.quantile(.80))
    trend = df.htf_1h_trend_3period_bps
    vol = df.htf_1h_volatility_8periods
    df = df.copy()
    df["regime_trend"] = np.select(
        [trend > trend_cut, trend < -trend_cut],
        ["trend_up", "trend_down"], default="range_or_weak_trend")
    df["regime_vol"] = np.select(
        [vol <= vol_lo, vol >= vol_hi],
        ["low_volatility", "high_volatility"], default="middle_volatility")
    invalid_regime = trend.isna() | vol.isna()
    df.loc[invalid_regime, ["regime_trend", "regime_vol"]] = np.nan
    thresholds = {
        "trend_abs_q60_bps": trend_cut, "volatility_q30": vol_lo,
        "volatility_q70": vol_hi, "momentum_3bars_q60": mom3_q60,
        "momentum_3bars_q80": mom3_q80, "momentum_6bars_q20": mom6_q20, "momentum_6bars_q60": mom6_q60,
        "momentum_6bars_q80": mom6_q80,
        "thresholds_estimated_only_on": "2026-10-01 through 2026-10-20 UTC"
    }
    return df, thresholds

def make_candidates(df):
    x, thresholds = add_regimes(df)
    # These four candidates are predeclared from EXP-0005 regime-conditioned results.
    # Quantile thresholds are frozen from the development period.
    rules = {
        "CAND_A_downtrend_midvol_long_mom6_q1": (
            (x.regime_trend == "trend_down") & (x.regime_vol == "middle_volatility") &
            (x.momentum_6bars_bps <= thresholds["momentum_6bars_q20"]), 1),
        "CAND_B_range_midvol_short_mom3_q4": (
            (x.regime_trend == "range_or_weak_trend") & (x.regime_vol == "middle_volatility") &
            (x.momentum_3bars_bps > thresholds["momentum_3bars_q60"]) &
            (x.momentum_3bars_bps <= thresholds["momentum_3bars_q80"]), -1),
        "CAND_C_downtrend_midvol_short_mom3_q5": (
            (x.regime_trend == "trend_down") & (x.regime_vol == "middle_volatility") &
            (x.momentum_3bars_bps > thresholds["momentum_3bars_q80"]), -1),
        "CAND_D_range_midvol_short_mom6_q4": (
            (x.regime_trend == "range_or_weak_trend") & (x.regime_vol == "middle_volatility") &
            (x.momentum_6bars_bps > thresholds["momentum_6bars_q60"]) &
            (x.momentum_6bars_bps <= thresholds["momentum_6bars_q80"]), -1)
    }
    events = []
    for name, (mask, side) in rules.items():
        z = x[mask & x.eligible_bar].copy()
        z["candidate"] = name
        z["side_sign"] = side
        z["split"] = np.where(z.bar_start < DEV_END, "development_oct01_20",
                     "later_period_previously_inspected_oct21_31")
        z["entry_sec"] = z.bar_start.astype("int64") + 300
        z["atr_bps"] = z.range_mean_6bars
        z = z[np.isfinite(z.atr_bps) & (z.atr_bps > 0)]
        events.append(z[["candidate","side_sign","split","bar_start","entry_sec","atr_bps",
                        "m1_flow_imbalance_5m","m1_5m_return_bps","m1_last_return_bps",
                        "m1_last_flow_imbalance","m1_directional_consistency","m1_last_minute_agrees",
                        "momentum_6bars_bps","momentum_3bars_bps","flow_imbalance_6bars",
                        "depth_imbalance","depth_imbalance_change","volume_z_12bars",
                        "trade_count_z_12bars","mean_spread_bps","htf_1h_trend_3period_bps",
                        "htf_1h_volatility_8periods","utc_hour"]])
    out = pd.concat(events, ignore_index=True) if events else pd.DataFrame()
    return out, thresholds

def load_seconds(source):
    import duckdb
    con = duckdb.connect()
    con.execute("SET memory_limit='4GB'")
    con.execute("SET threads=2")
    # The joined panel can repeat seconds at daily archive boundaries. Rebuild
    # the execution path from raw per-second book files and retain the latest
    # exchange-time quote in each second; this preserves an observed quote.
    book_glob = str((source.parent / "book_seconds" / "*.parquet").resolve()).replace("'", "''")
    d = con.execute(f"""
      SELECT sec::BIGINT sec,
             arg_max(mid, exchTimeMs)::DOUBLE mid,
             arg_max(spread_bps, exchTimeMs)::DOUBLE spread_bps
      FROM read_parquet('{book_glob}')
      WHERE mid>0 AND isfinite(mid) AND spread_bps>=0
      GROUP BY sec
      ORDER BY sec
    """).fetchdf()
    con.close()
    return d.sec.to_numpy(dtype=np.int64), d.mid.to_numpy(dtype=np.float64), d.spread_bps.fillna(0).to_numpy(dtype=np.float64)

def path_metrics(events, secs, mids, spreads):
    rows=[]
    for e in events.itertuples(index=False):
        i=int(np.searchsorted(secs, e.entry_sec))
        if i >= len(secs) or secs[i] != e.entry_sec:
            continue
        entry_mid=mids[i]
        sign=int(e.side_sign)
        for minutes in HORIZONS_MIN:
            end_sec=int(e.entry_sec+minutes*60)
            j=int(np.searchsorted(secs,end_sec,side="right"))
            if j <= i+1:
                continue
            # Require observed coverage throughout the window; no silent interpolation.
            if secs[j-1] < end_sec-1 or np.max(np.diff(secs[i:j])) > 2:
                continue
            directional=(mids[i:j]/entry_mid-1.0)*10000*sign
            rows.append({
                "candidate":e.candidate,"split":e.split,"direction":"long" if sign==1 else "short",
                "horizon_minutes":minutes,"signal_count":1,
                "mfe_bps":float(np.max(directional)),"mae_bps":float(np.min(directional)),
                "time_to_mfe_seconds":int(secs[i+int(np.argmax(directional))]-e.entry_sec),
                "time_to_mae_seconds":int(secs[i+int(np.argmin(directional))]-e.entry_sec),
                "close_directional_bps":float(directional[-1])
            })
    return pd.DataFrame(rows)

def replay_one(events, secs, mids, spreads, max_minutes, stop_mult=None, target_r=None):
    # One position at a time. Entries are next exact observed second after the completed 5m decision.
    # Entry/exit cross the observed quote spread; exits are filled at the first observed quote
    # after the midpoint stop/target trigger, so gap-through losses are not clipped to stop price.
    z=events.sort_values("entry_sec")
    trades=[]
    next_free_sec=-1
    for e in z.itertuples(index=False):
        entry_sec=int(e.entry_sec)
        if entry_sec <= next_free_sec:
            continue
        i=int(np.searchsorted(secs,entry_sec))
        if i>=len(secs) or secs[i]!=entry_sec:
            continue
        sign=int(e.side_sign); entry_mid=float(mids[i]); entry_spread=float(spreads[i])
        entry_fill=entry_mid*(1+sign*entry_spread/20000)
        end_sec=entry_sec+max_minutes*60
        j=int(np.searchsorted(secs,end_sec,side="right"))
        if j<=i+1 or secs[j-1]<end_sec-1 or np.max(np.diff(secs[i:j]))>2:
            continue
        path=(mids[i:j]/entry_mid-1)*10000*sign
        exit_idx=len(path)-1; reason="time"
        if stop_mult is not None and target_r is not None:
            risk=float(e.atr_bps)*stop_mult
            target=risk*target_r
            stop_hit=np.flatnonzero(path<=-risk)
            target_hit=np.flatnonzero(path>=target)
            first_stop=int(stop_hit[0]) if len(stop_hit) else None
            first_target=int(target_hit[0]) if len(target_hit) else None
            candidates=[(v,k) for v,k in [(first_stop,"stop"),(first_target,"target")] if v is not None]
            if candidates:
                exit_idx,reason=min(candidates,key=lambda x:x[0])
        exit_mid=float(mids[i+exit_idx]); exit_spread=float(spreads[i+exit_idx])
        exit_fill=exit_mid*(1-sign*exit_spread/20000)
        gross=sign*(exit_fill/entry_fill-1)*10000
        trades.append({
            "candidate":e.candidate,"split":e.split,"side":"long" if sign==1 else "short",
            "entry_sec":entry_sec,"exit_sec":int(secs[i+exit_idx]),
            "hold_seconds":int(secs[i+exit_idx]-entry_sec),"exit_reason":reason,
            "atr_bps":float(e.atr_bps),"stop_mult":stop_mult,"target_R":target_r,
            "gross_after_spread_bps":float(gross),
            "bar_start":int(e.bar_start),
            "entry_utc_hour":int(e.entry_sec % 86400 // 3600),
            "momentum_6bars_bps":float(e.momentum_6bars_bps),
            "momentum_3bars_bps":float(e.momentum_3bars_bps),
            "flow_imbalance_6bars":float(e.flow_imbalance_6bars),
            "depth_imbalance":float(e.depth_imbalance),
            "depth_imbalance_change":float(e.depth_imbalance_change),
            "volume_z_12bars":float(e.volume_z_12bars),
            "trade_count_z_12bars":float(e.trade_count_z_12bars),
            "mean_spread_bps":float(e.mean_spread_bps),
            "htf_1h_trend_3period_bps":float(e.htf_1h_trend_3period_bps),
            "htf_1h_volatility_8periods":float(e.htf_1h_volatility_8periods),
            "m1_flow_imbalance_5m":float(e.m1_flow_imbalance_5m),
            "m1_5m_return_bps":float(e.m1_5m_return_bps),
            "m1_last_return_bps":float(e.m1_last_return_bps),
            "m1_last_flow_imbalance":float(e.m1_last_flow_imbalance),
            "m1_directional_consistency":float(e.m1_directional_consistency)
        })
        next_free_sec=int(secs[i+exit_idx])
    return pd.DataFrame(trades)

def summarize(trades, cost):
    if trades.empty:
        return None
    t=trades.copy().sort_values("entry_sec").reset_index(drop=True)
    t["net_bps"]=t.gross_after_spread_bps-cost
    r=t.net_bps.to_numpy(dtype=float)
    wins=r[r>0]; losses=r[r<0]
    gp=float(wins.sum()); gl=float(-losses.sum())
    eq=np.cumsum(r); peak=np.maximum.accumulate(np.r_[0,eq])[1:]
    dd=peak-eq
    day=pd.to_datetime(t.entry_sec,unit="s",utc=True).dt.date
    daily=t.assign(day=day).groupby("day").net_bps.sum()
    consec_loss=consec_win=max_consec_loss=max_consec_win=0
    for v in r:
        if v<0:
            consec_loss+=1; consec_win=0
        elif v>0:
            consec_win+=1; consec_loss=0
        else:
            consec_loss=consec_win=0
        max_consec_loss=max(max_consec_loss,consec_loss)
        max_consec_win=max(max_consec_win,consec_win)
    avg_win=float(wins.mean()) if len(wins) else None
    avg_loss=float(losses.mean()) if len(losses) else None
    payoff=(avg_win/abs(avg_loss)) if avg_win is not None and avg_loss not in (None,0) else None
    breakeven=(abs(avg_loss)/(avg_win+abs(avg_loss))) if avg_win is not None and avg_loss is not None and (avg_win+abs(avg_loss))>0 else None
    daily_values=daily.to_numpy(dtype=float)
    daily_std=float(np.std(daily_values,ddof=1)) if len(daily_values)>1 else None
    downside=np.minimum(daily_values,0.0)
    downside_dev=float(np.sqrt(np.mean(downside**2))) if len(daily_values) else None
    daily_eq=np.cumsum(daily_values)
    daily_peak=np.maximum.accumulate(np.r_[0,daily_eq])[1:]
    daily_dd=daily_peak-daily_eq
    # Cluster-bootstrap by UTC trading day, preserving all trades within each sampled day.
    day_groups=[g.net_bps.to_numpy(dtype=float) for _,g in t.assign(day=day).groupby("day",sort=True)]
    rng=np.random.default_rng(42)
    boot=[]
    if len(day_groups)>=5:
        for _ in range(2000):
            picks=rng.integers(0,len(day_groups),size=len(day_groups))
            sample=np.concatenate([day_groups[i] for i in picks if len(day_groups[i])])
            if len(sample): boot.append(float(sample.mean()))
    ci_low=float(np.quantile(boot,.025)) if boot else None
    ci_high=float(np.quantile(boot,.975)) if boot else None
    underwater=dd>0
    max_underwater_trades=0; max_underwater_seconds=0; run_start=None
    for i,is_under in enumerate(underwater):
        if is_under and run_start is None:
            run_start=i
        if (not is_under or i==len(underwater)-1) and run_start is not None:
            last=i-1 if not is_under else i
            max_underwater_trades=max(max_underwater_trades,last-run_start+1)
            max_underwater_seconds=max(max_underwater_seconds,int(t.exit_sec.iloc[last]-t.entry_sec.iloc[run_start]))
            run_start=None
    risk=(t.atr_bps*t.stop_mult) if "stop_mult" in t.columns else pd.Series(np.nan,index=t.index)
    risk_values=pd.to_numeric(risk,errors="coerce").to_numpy(dtype=float)
    r_multiple=np.where(np.isfinite(risk_values)&(risk_values>0),r/risk_values,np.nan)
    valid_r=r_multiple[np.isfinite(r_multiple)]
    r_wins=valid_r[valid_r>0]; r_losses=valid_r[valid_r<0]
    span=max(1,int(t.exit_sec.max()-t.entry_sec.min()))
    total_net=float(r.sum())
    max_dd=float(dd.max()) if len(dd) else 0.0
    return {
        "trades":int(len(t)),
        "win_rate_net":float((r>0).mean()),
        "loss_rate_net":float((r<0).mean()),
        "breakeven_trade_pct":float((r==0).mean()),
        "mean_net_bps":float(r.mean()),"median_net_bps":float(np.median(r)),
        "p01_net_bps":float(np.quantile(r,.01)),"p05_net_bps":float(np.quantile(r,.05)),
        "p95_net_bps":float(np.quantile(r,.95)),"p99_net_bps":float(np.quantile(r,.99)),
        "average_win_bps":avg_win,"average_loss_bps":avg_loss,
        "average_win_loss_ratio":payoff,"breakeven_win_rate":breakeven,
        "profit_factor_net":gp/gl if gl>0 else None,
        "gross_profit_net_bps":gp,"gross_loss_net_bps":gl,"total_net_bps":total_net,
        "max_drawdown_bps":max_dd,"max_drawdown_trades":int(max_underwater_trades),
        "max_drawdown_duration_seconds":int(max_underwater_seconds),
        "recovery_factor":total_net/max_dd if max_dd>0 else None,
        "worst_trade_bps":float(r.min()),"best_trade_bps":float(r.max()),
        "max_consecutive_losses":int(max_consec_loss),"max_consecutive_wins":int(max_consec_win),
        "mean_holding_minutes":float(t.hold_seconds.mean()/60),
        "median_holding_minutes":float(t.hold_seconds.median()/60),
        "mean_trades_per_day":float(len(t)/len(daily)) if len(daily) else None,
        "positive_days_pct":float((daily>0).mean()),"trading_days":int(len(daily)),
        "mean_daily_net_bps":float(daily.mean()) if len(daily) else None,
        "median_daily_net_bps":float(daily.median()) if len(daily) else None,
        "daily_net_std_bps":daily_std,
        "daily_sharpe_unannualized":float(daily.mean()/daily_std) if daily_std and daily_std>0 else None,
        "daily_sortino_unannualized":float(daily.mean()/downside_dev) if downside_dev and downside_dev>0 else None,
        "max_daily_drawdown_bps":float(daily_dd.max()) if len(daily_dd) else 0.0,
        "worst_day_net_bps":float(daily.min()) if len(daily) else None,
        "best_day_net_bps":float(daily.max()) if len(daily) else None,
        "mean_trade_net_bps_cluster_bootstrap_95ci_low":ci_low,
        "mean_trade_net_bps_cluster_bootstrap_95ci_high":ci_high,
        "time_in_market_pct_of_sample":float(t.hold_seconds.sum()/span),
        "mean_R_multiple":float(np.mean(valid_r)) if len(valid_r) else None,
        "median_R_multiple":float(np.median(valid_r)) if len(valid_r) else None,
        "profit_factor_R":float(r_wins.sum()/-r_losses.sum()) if len(r_losses) and -r_losses.sum()>0 else None,
        "R_multiple_observations":int(len(valid_r)),
        "gross_mean_bps_before_extra_cost":float(t.gross_after_spread_bps.mean()),
        "extra_roundtrip_cost_bps":float(cost)
    }

def main():
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)
    print("BUILDING_FEATURES",flush=True)
    base=add_features(build_bars(SOURCE))
    base=add_multi_timeframe_features(base,SOURCE)
    events,thresholds=make_candidates(base)
    if events.empty:
        raise RuntimeError("No candidate signals produced")
    print("LOADING_SECOND_LEVEL_EXECUTION_PATH",len(events),flush=True)
    secs,mids,spreads=load_seconds(SOURCE)
    # Fail closed on malformed execution paths: duplicate/out-of-order seconds or
    # non-positive prices would invalidate next-second entries and barrier ordering.
    if len(secs) == 0 or len(secs) != len(mids) or len(secs) != len(spreads):
        raise RuntimeError("Invalid or empty second-level execution arrays")
    if np.any(np.diff(secs) <= 0):
        raise RuntimeError("Execution seconds are not strictly increasing and unique")
    if np.any(~np.isfinite(mids)) or np.any(mids <= 0):
        raise RuntimeError("Execution path contains non-finite or non-positive midpoint")
    max_gap = int(np.max(np.diff(secs))) if len(secs) > 1 else 0
    print("EXECUTION_PATH_QA", json.dumps({
        "rows": int(len(secs)), "first_sec": int(secs[0]),
        "last_sec": int(secs[-1]), "max_gap_seconds": max_gap,
        "unique_strictly_increasing": True
    }), flush=True)
    mfe=path_metrics(events,secs,mids,spreads)
    mfe_summary=(mfe.groupby(["candidate","split","horizon_minutes"])
        .agg(observations=("signal_count","sum"),mean_mfe_bps=("mfe_bps","mean"),
             median_mfe_bps=("mfe_bps","median"),mean_mae_bps=("mae_bps","mean"),
             median_mae_bps=("mae_bps","median"),mean_close_bps=("close_directional_bps","mean"),
             median_time_to_mfe_s=("time_to_mfe_seconds","median"),
             median_time_to_mae_s=("time_to_mae_seconds","median")).reset_index())
    mfe_summary.to_csv(OUT/"candidate_mfe_mae.csv",index=False)
    # Filter ablation and fixed time exits.
    all_trades=[]; summary_rows=[]
    for candidate, group in events.groupby("candidate"):
      sign=int(group.side_sign.iloc[0])
      filter_specs = [
        ("none", group.index),
        ("m1_5m_flow_agrees", group.index[group.m1_flow_imbalance_5m*sign>0]),
        ("m1_5m_return_agrees", group.index[group.m1_5m_return_bps*sign>0]),
        ("m1_last_minute_flow_agrees", group.index[group.m1_last_flow_imbalance*sign>0]),
        ("m1_last_minute_return_agrees", group.index[group.m1_last_return_bps*sign>0]),
        ("m1_path_consistency_ge_0_6", group.index[(group.m1_5m_return_bps*sign>0)&(group.m1_directional_consistency>=0.6)]),
        ("m1_path_consistency_ge_0_8", group.index[(group.m1_5m_return_bps*sign>0)&(group.m1_directional_consistency>=0.8)]),
      ]
      for filter_name, selected_index in filter_specs:
        selected=group.loc[selected_index]
        for horizon in HORIZONS_MIN:
            tr=replay_one(selected,secs,mids,spreads,horizon)
            if not tr.empty:
                tr["entry_filter"]=filter_name; tr["exit_model"]="time"; tr["max_hold_minutes"]=horizon
                all_trades.append(tr)
                for split,part in tr.groupby("split"):
                    for cost in COSTS_BPS:
                        m=summarize(part,cost)
                        if m: summary_rows.append({"candidate":candidate,"entry_filter":filter_name,"split":split,
                            "exit_model":"time","max_hold_minutes":horizon,"stop_mult":None,"target_R":None,**m})
        for horizon in [15,60,180]:
          for stop in STOP_MULTS:
            for target in TARGET_R:
              tr=replay_one(selected,secs,mids,spreads,horizon,stop,target)
              if tr.empty: continue
              tr["entry_filter"]=filter_name; tr["exit_model"]="stop_target"; tr["max_hold_minutes"]=horizon
              all_trades.append(tr)
              for split,part in tr.groupby("split"):
                for cost in COSTS_BPS:
                    m=summarize(part,cost)
                    if m: summary_rows.append({"candidate":candidate,"entry_filter":filter_name,"split":split,
                        "exit_model":"stop_target","max_hold_minutes":horizon,"stop_mult":stop,"target_R":target,**m})
    if all_trades:
        ledger=pd.concat(all_trades,ignore_index=True)
        ledger.to_parquet(OUT/"candidate_trade_ledger.parquet",index=False)
        # CSV mirror makes the exact trade ledger inspectable without a Parquet engine.
        ledger.to_csv(OUT/"candidate_trade_ledger.csv",index=False)
    pd.DataFrame(summary_rows).to_csv(OUT/"candidate_trade_replay_summary.csv",index=False)
    events.to_csv(OUT/"candidate_signal_events.csv",index=False)
    metadata={
      "source_run_id":49125652559,"instrument":"OKX BTC-USDT-SWAP",
      "source_rows_seconds":int(len(secs)),"execution_quote_source":"original book_seconds archives; latest exchTimeMs quote retained per UTC second","candidate_signal_events":int(len(events)),
      "candidates":{
        "CAND_A_downtrend_midvol_long_mom6_q1":"Completed 1h downtrend, middle 1h volatility, 5m 6-bar momentum at or below development q20; long.",
        "CAND_B_range_midvol_short_mom3_q4":"Completed 1h range/weak trend, middle volatility, 5m 3-bar momentum above development q60 and at/below q80; short.",
        "CAND_C_downtrend_midvol_short_mom3_q5":"Completed 1h downtrend, middle volatility, 5m 3-bar momentum above development q80; short.",
        "CAND_D_range_midvol_short_mom6_q4":"Completed 1h range/weak trend, middle volatility, 5m 6-bar momentum between development q60 and q80; short."
      },
      "entry":"After completed 5m bar, enter at next exact observed second. Marketable fill approximated by crossing half the observed spread.",
      "exit":"Time exits 1,5,15,30,60,180 minutes; stop/target exits on observed 1-second midpoint trigger with exit at next observed quote and full observed spread crossing. Gap-through is not clipped to stop price.",
      "stop_target_grid":{"stop_distance":"0.75, 1.0, 1.5 times 6-bar mean 5m range","target":"1.0, 1.5, 2.0 times stop distance","max_hold_minutes":[15,60,180]},
      "entry_filter_ablation":["none","completed 5m return agrees","completed 5m aggregate flow agrees","final 1m return agrees","final 1m flow agrees","completed 5m direction agrees and at least 60% of its 1m bars agree","completed 5m direction agrees and at least 80% of its 1m bars agree"],
      "extra_cost_sensitivities_bps_roundtrip":COSTS_BPS,
      "thresholds":thresholds,
      "split":"Oct 1-20 development; Oct 21-31 previously inspected partial segment, NOT pristine holdout",
      "limitations":[
        "One month and one instrument; no untouched validation period.",
        "October 31 source coverage ends at 15:59:59.878 UTC.",
        "No OKX fee tier, funding payments, queue position, partial fills, market impact or variable latency is modeled.",
        "Spread is crossed using observed one-second quote spread; no additional adverse-selection model.",
        "Stop/target triggers use one-second midpoint and may miss intra-second touches and order-book execution details.",
        "The candidate rules were selected after inspecting the same October sample; results are exploratory and exposed to selection bias.",
        "Trades are non-overlapping within each candidate/filter/exit configuration; different configurations are independent replays."
      ]
    }
    (OUT/"candidate_replay_metadata.json").write_text(json.dumps(metadata,indent=2))
    print("REPLAY_COMPLETE",json.dumps(metadata,indent=2),flush=True)
    print("SUMMARY_ROWS",len(summary_rows),flush=True)

if __name__=="__main__":
    main()
