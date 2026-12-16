#!/usr/bin/env python3
"""EXP-0026A: full-market source-separated aggressive-flow absorption event catalogue."""
from pathlib import Path
import json
import duckdb
import numpy as np
import pandas as pd

BOOK=Path("input/q3_joined.parquet")
AGG=Path("input/minute_price_source_aggregates.parquet")
PROFILES=Path("input/volume_profile_features.csv")
OUT=Path("research-output/exp0026a-absorption-event-catalogue")
OUT.mkdir(parents=True,exist_ok=True)
HORIZONS=(1,5,15,30,60,180)
START_DEV=pd.Timestamp("2026-10-21",tz="UTC")

def main():
    for p in (BOOK,AGG,PROFILES):
        if not p.exists(): raise FileNotFoundError(p)
    con=duckdb.connect()
    con.execute("SET memory_limit='6GB'")
    con.execute("SET threads=2")
    book_sql=f"""
      SELECT CAST(FLOOR(sec/60.0) AS BIGINT)*60 AS minute_sec,
        COUNT(*)::BIGINT AS book_observations,
        MIN(sec)::BIGINT AS first_sec, MAX(sec)::BIGINT AS last_sec,
        FIRST(mid ORDER BY sec) AS open_mid, MAX(mid) AS high_mid,
        MIN(mid) AS low_mid, LAST(mid ORDER BY sec) AS close_mid,
        AVG(spread_bps) AS spread_bps,
        AVG(bid_depth_10) AS avg_bid_depth_10,
        AVG(ask_depth_10) AS avg_ask_depth_10,
        AVG(book_imbalance_10) AS avg_book_imbalance_10
      FROM read_parquet('{BOOK.as_posix()}')
      GROUP BY 1 ORDER BY 1
    """
    book=con.execute(book_sql).fetchdf()
    flow_sql=f"""
      SELECT CAST(FLOOR(minute_ms/60000.0) AS BIGINT)*60 AS minute_sec,
        source,
        SUM(buy_qty_native) AS buy_qty,
        SUM(sell_qty_native) AS sell_qty,
        SUM(qty_native) AS total_qty,
        SUM(trade_count) AS trade_count
      FROM read_parquet('{AGG.as_posix()}')
      WHERE source IN ('0','1')
      GROUP BY 1,2
    """
    flow=con.execute(flow_sql).fetchdf()
    con.close()
    flow["source"]=flow.source.astype(str)
    wide=flow.pivot(index="minute_sec",columns="source",
                    values=["buy_qty","sell_qty","total_qty","trade_count"])
    wide.columns=[f"{metric}_{'normal' if src=='0' else 'rpi'}" for metric,src in wide.columns]
    wide=wide.reset_index()
    d=book.merge(wide,on="minute_sec",how="left",validate="one_to_one")
    for c in ["buy_qty_normal","sell_qty_normal","total_qty_normal","trade_count_normal",
              "buy_qty_rpi","sell_qty_rpi","total_qty_rpi","trade_count_rpi"]:
        if c not in d: d[c]=0.0
        d[c]=d[c].fillna(0.0)
    d=d.sort_values("minute_sec").reset_index(drop=True)
    d["minute_close_ms"]=(d.minute_sec+60)*1000
    d["dt"]=pd.to_datetime(d.minute_close_ms,unit="ms",utc=True)
    d["normal_signed_flow"]=d.buy_qty_normal-d.sell_qty_normal
    d["normal_delta_ratio"]=d.normal_signed_flow/(d.buy_qty_normal+d.sell_qty_normal).replace(0,np.nan)
    d["rpi_signed_flow"]=d.buy_qty_rpi-d.sell_qty_rpi
    d["rpi_delta_ratio"]=d.rpi_signed_flow/(d.buy_qty_rpi+d.sell_qty_rpi).replace(0,np.nan)
    d["rpi_share"]=d.total_qty_rpi/(d.total_qty_rpi+d.total_qty_normal).replace(0,np.nan)
    d["valid_minute"]=(d.book_observations>=50)&((d.last_sec-d.first_sec)>=49)

    # Five-minute effort/result windows. Require five consecutive completed minutes.
    d["sell_effort_5m"]=d.sell_qty_normal.rolling(5,min_periods=5).sum()
    d["buy_effort_5m"]=d.buy_qty_normal.rolling(5,min_periods=5).sum()
    d["normal_signed_flow_5m"]=d.normal_signed_flow.rolling(5,min_periods=5).sum()
    d["normal_total_flow_5m"]=(d.buy_qty_normal+d.sell_qty_normal).rolling(5,min_periods=5).sum()
    d["ret_5m_bps"]=(d.close_mid/d.open_mid.shift(4)-1)*10000
    d["sell_progress_bps"]=(-d.ret_5m_bps).clip(lower=0)
    d["buy_progress_bps"]=d.ret_5m_bps.clip(lower=0)
    d["sell_impact_bps_per_1000"]=d.sell_progress_bps/d.sell_effort_5m.replace(0,np.nan)*1000
    d["buy_impact_bps_per_1000"]=d.buy_progress_bps/d.buy_effort_5m.replace(0,np.nan)*1000
    d["bid_depth_5m_avg"]=d.avg_bid_depth_10.rolling(5,min_periods=5).mean()
    d["ask_depth_5m_avg"]=d.avg_ask_depth_10.rolling(5,min_periods=5).mean()
    d["book_imbalance_5m"]=d.avg_book_imbalance_10.rolling(5,min_periods=5).mean()
    d["bid_depth_change_5m_pct"]=(d.bid_depth_5m_avg/d.bid_depth_5m_avg.shift(5)-1)*100
    d["ask_depth_change_5m_pct"]=(d.ask_depth_5m_avg/d.ask_depth_5m_avg.shift(5)-1)*100
    contiguous5=(d.minute_sec-d.minute_sec.shift(4)==240)&(d.valid_minute.rolling(5,min_periods=5).sum()==5)
    contiguous10=(d.minute_sec-d.minute_sec.shift(9)==540)&(d.valid_minute.rolling(10,min_periods=10).sum()==10)
    for col in ["sell_effort_5m","buy_effort_5m","ret_5m_bps","sell_impact_bps_per_1000",
                "buy_impact_bps_per_1000","bid_depth_change_5m_pct","ask_depth_change_5m_pct",
                "book_imbalance_5m"]:
        d.loc[~contiguous5,col]=np.nan
    d.loc[~contiguous10,["bid_depth_change_5m_pct","ask_depth_change_5m_pct"]]=np.nan

    # Trailing six-hour quantiles exclude the current minute (closed='left').
    indexed=d.set_index("dt")
    d["sell_effort_q90_prior_6h"]=indexed.sell_effort_5m.rolling("6h",closed="left",min_periods=180).quantile(.90).to_numpy()
    d["buy_effort_q90_prior_6h"]=indexed.buy_effort_5m.rolling("6h",closed="left",min_periods=180).quantile(.90).to_numpy()
    d["sell_impact_q25_prior_6h"]=indexed.sell_impact_bps_per_1000.rolling("6h",closed="left",min_periods=180).quantile(.25).to_numpy()
    d["buy_impact_q25_prior_6h"]=indexed.buy_impact_bps_per_1000.rolling("6h",closed="left",min_periods=180).quantile(.25).to_numpy()

    # Setup definitions are event labels, not trade signals. Normal public flow is
    # primary; RPI stays separate as a context field.
    d["sell_absorption_setup"]=(
        d.sell_effort_5m.ge(d.sell_effort_q90_prior_6h)&
        d.sell_impact_bps_per_1000.le(d.sell_impact_q25_prior_6h)&
        d.bid_depth_change_5m_pct.ge(0)&d.book_imbalance_5m.ge(0)&
        d.valid_minute&contiguous5&contiguous10
    )
    d["buy_absorption_setup"]=(
        d.buy_effort_5m.ge(d.buy_effort_q90_prior_6h)&
        d.buy_impact_bps_per_1000.le(d.buy_impact_q25_prior_6h)&
        d.ask_depth_change_5m_pct.ge(0)&d.book_imbalance_5m.le(0)&
        d.valid_minute&contiguous5&contiguous10
    )
    # Confirm on the next completed minute: price breaks the setup minute's
    # opposite extreme and normal public flow turns in the new direction.
    d["confirm_long"]=(
        d.sell_absorption_setup.shift(1).fillna(False)&
        (d.minute_sec-d.minute_sec.shift(1)==60)&
        (d.close_mid>d.high_mid.shift(1))&(d.normal_signed_flow>0)&d.valid_minute
    )
    d["confirm_short"]=(
        d.buy_absorption_setup.shift(1).fillna(False)&
        (d.minute_sec-d.minute_sec.shift(1)==60)&
        (d.close_mid<d.low_mid.shift(1))&(d.normal_signed_flow<0)&d.valid_minute
    )
    raw=[]
    for i in np.flatnonzero(d.confirm_long.to_numpy(dtype=bool)):
        setup=d.iloc[i-1]; conf=d.iloc[i]
        raw.append(make_event(setup,conf,"long"))
    for i in np.flatnonzero(d.confirm_short.to_numpy(dtype=bool)):
        setup=d.iloc[i-1]; conf=d.iloc[i]
        raw.append(make_event(setup,conf,"short"))
    raw_df=pd.DataFrame(raw)
    if raw_df.empty:
        raw_df=pd.DataFrame(columns=["direction","setup_minute_sec","trigger_minute_sec","trigger_close_ms"])
    raw_df=raw_df.sort_values("trigger_minute_sec").reset_index(drop=True) if len(raw_df) else raw_df
    # Merge repeated same-direction confirmations inside one five-minute episode.
    kept=[]; last_by_dir={"long":-10**18,"short":-10**18}
    for r in raw_df.to_dict("records"):
        direction=r["direction"]; t=int(r["trigger_minute_sec"])
        if t-last_by_dir[direction]<300: continue
        kept.append(r); last_by_dir[direction]=t
    events=pd.DataFrame(kept)
    if len(events):
        events["episode_id"]=[f"absorb_{r.direction}_{int(r.trigger_close_ms)}" for r in events.itertuples()]
        events["split"]=np.where(events.trigger_close_ms<pd.Timestamp("2026-10-21",tz="UTC").value//1_000_000,
                                 "development_oct01_20","later_period_previously_inspected_oct21_31")
        # Attach only the most recent completed profile at or before the confirmation close.
        prof=pd.read_csv(PROFILES)
        prof=prof.sort_values("close_ms")
        events=pd.merge_asof(events.sort_values("trigger_close_ms"),
            prof[["close_ms","vp_1h_normal_poc_price","vp_1h_normal_vah_price",
                  "vp_4h_normal_poc_price","vp_1h_normal_delta_ratio",
                  "vp_1h_rpi_delta_ratio","vp_1h_normal_value_location"]].sort_values("close_ms"),
            left_on="trigger_close_ms",right_on="close_ms",direction="backward")
        events["distance_to_1h_poc_bps"]=(events.vp_1h_normal_poc_price/events.trigger_mid-1)*10000
        events["distance_to_1h_vah_bps"]=(events.vp_1h_normal_vah_price/events.trigger_mid-1)*10000
        events=events.drop(columns=["close_ms"])
    else:
        events["episode_id"]=pd.Series(dtype=str)
        events["split"]=pd.Series(dtype=str)
    # Event path outcomes from the next minute onwards; mid OHLC MFE/MAE are
    # diagnostics and cannot establish exact intraminute stop/target ordering.
    outcomes=[]
    if len(events):
        minute_to_idx={int(v):i for i,v in enumerate(d.minute_sec)}
        for r in events.itertuples(index=False):
            idx=minute_to_idx.get(int(r.trigger_minute_sec))
            if idx is None: continue
            entry=float(r.trigger_mid); sign=1 if r.direction=="long" else -1
            for h in HORIZONS:
                lo=idx+1; hi=idx+h+1
                if hi>len(d): continue
                fut=d.iloc[lo:hi]
                if len(fut)!=h or not (np.diff(fut.minute_sec.to_numpy(dtype=np.int64))==60).all():
                    continue
                exit_price=float(fut.iloc[-1].close_mid)
                gross=sign*np.log(exit_price/entry)*10000
                spread_cost=(float(r.trigger_spread_bps)+float(fut.iloc[-1].spread_bps))/2
                net=gross-spread_cost-2.0
                if sign==1:
                    mfe=(float(fut.high_mid.max())/entry-1)*10000
                    mae=(float(fut.low_mid.min())/entry-1)*10000
                else:
                    mfe=(entry/float(fut.low_mid.min())-1)*10000
                    mae=(entry/float(fut.high_mid.max())-1)*10000
                outcomes.append({"episode_id":r.episode_id,"direction":r.direction,"split":r.split,
                    "trigger_close_ms":int(r.trigger_close_ms),"utc_date":pd.to_datetime(r.trigger_close_ms,unit="ms",utc=True).date().isoformat(),
                    "horizon_min":h,"gross_mid_return_bps":gross,"spread_cost_bps":spread_cost,
                    "net_after_spread_plus2bps":net,"mfe_mid_bps":mfe,"mae_mid_bps":mae,
                    "distance_to_1h_poc_bps":r.distance_to_1h_poc_bps,
                    "distance_to_1h_vah_bps":r.distance_to_1h_vah_bps})
    out=pd.DataFrame(outcomes)
    # Summaries and setup/confirmation counts.
    if len(out):
        summary=out.groupby(["direction","split","horizon_min"]).agg(
            episodes=("episode_id","nunique"),active_dates=("utc_date","nunique"),
            mean_net_bps=("net_after_spread_plus2bps","mean"),
            median_net_bps=("net_after_spread_plus2bps","median"),
            win_rate_pct=("net_after_spread_plus2bps",lambda x:(x>0).mean()*100),
            p10_net_bps=("net_after_spread_plus2bps",lambda x:x.quantile(.10)),
            p90_net_bps=("net_after_spread_plus2bps",lambda x:x.quantile(.90)),
            median_mfe_bps=("mfe_mid_bps","median"),median_mae_bps=("mae_mid_bps","median")
        ).reset_index()
    else:
        summary=pd.DataFrame()
    counts=pd.DataFrame([
      {"direction":"long","raw_setups":int(d.sell_absorption_setup.sum()),
       "raw_confirmations":int(d.confirm_long.sum()),
       "deduplicated_episodes":int((events.direction=="long").sum()) if len(events) else 0},
      {"direction":"short","raw_setups":int(d.buy_absorption_setup.sum()),
       "raw_confirmations":int(d.confirm_short.sum()),
       "deduplicated_episodes":int((events.direction=="short").sum()) if len(events) else 0},
    ])
    d.drop(columns=["dt"]).to_csv(OUT/"one_minute_absorption_features.csv",index=False)
    raw_df.to_csv(OUT/"raw_confirmation_triggers.csv",index=False)
    events.to_csv(OUT/"confirmed_absorption_episodes.csv",index=False)
    out.to_csv(OUT/"event_outcomes.csv",index=False)
    summary.to_csv(OUT/"event_outcome_summary.csv",index=False)
    counts.to_csv(OUT/"setup_confirmation_counts.csv",index=False)
    meta={
      "experiment":"EXP-0026A full-market source-separated absorption event catalogue",
      "input_book":"EXP-0007 q3_joined one-second orderbook and trade aggregation",
      "input_trade_prints":"EXP-0023A exact minute-price-source aggregates; normal source 0 and RPI source 1 separate",
      "input_profiles":"EXP-0023B causal profile features; latest completed 5m profile backward as-of joined",
      "one_minute_bars":"OHLC of sampled one-second mid; 1m normal/RPI buy/sell contract quantities; average 10-level depth and book imbalance",
      "setup_long":"Trailing 6h q90 normal sell effort + trailing 6h q25 sell price-impact-per-1000-contract + non-decreasing 10-level bid depth over current 5m vs preceding 5m + non-negative average 10-level book imbalance",
      "setup_short":"Mirror: trailing 6h q90 normal buy effort + trailing 6h q25 buy price-impact-per-1000-contract + non-decreasing 10-level ask depth + non-positive average book imbalance",
      "confirmation_long":"Next completed 1m close above setup-minute high with positive normal-trade signed flow",
      "confirmation_short":"Next completed 1m close below setup-minute low with negative normal-trade signed flow",
      "quantile_policy":"Rolling six-hour thresholds exclude the current minute; at least 180 prior valid minute observations required",
      "deduplication":"Same-direction confirmation triggers within five minutes merged; retain first episode",
      "outcomes":"1/5/15/30/60/180m forward mid returns, MFE/MAE and spread crossing +2bps stress; discovery diagnostics only",
      "units":"Native OKX contract quantities; no BTC/USD conversion assumed",
      "limitations":[
        "Displayed depth persistence is not proof of passive absorption, cancellations or replenishment intent.",
        "The 1m OHLC is derived from sampled one-second midpoints, not official exchange candles.",
        "1m outcomes cannot resolve intraminute target/stop ordering or guarantee fills.",
        "Normal/RPI source separation applies to trade flow; book depth is venue displayed book and RPI is not assumed to be displayed.",
        "No exact liquidation feed or participant identities are available.",
        "One venue and one month; October 21-31 previously inspected; new-date validation required."
      ]
    }
    (OUT/"metadata.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps({"book_one_minute_rows":len(d),"raw_setup_counts":counts.to_dict(orient="records"),
      "raw_confirmation_triggers":len(raw_df),"deduplicated_episodes":len(events),
      "outcome_rows":len(out),"summary_rows":len(summary)},indent=2),flush=True)

def make_event(setup,conf,direction):
    return {
      "direction":direction,"setup_minute_sec":int(setup.minute_sec),
      "trigger_minute_sec":int(conf.minute_sec),"trigger_close_ms":int(conf.minute_close_ms),
      "trigger_mid":float(conf.close_mid),"trigger_spread_bps":float(conf.spread_bps),
      "setup_high_mid":float(setup.high_mid),"setup_low_mid":float(setup.low_mid),
      "normal_sell_effort_5m":float(setup.sell_effort_5m),
      "normal_buy_effort_5m":float(setup.buy_effort_5m),
      "normal_sell_impact_bps_per_1000":float(setup.sell_impact_bps_per_1000) if pd.notna(setup.sell_impact_bps_per_1000) else np.nan,
      "normal_buy_impact_bps_per_1000":float(setup.buy_impact_bps_per_1000) if pd.notna(setup.buy_impact_bps_per_1000) else np.nan,
      "bid_depth_change_5m_pct":float(setup.bid_depth_change_5m_pct),
      "ask_depth_change_5m_pct":float(setup.ask_depth_change_5m_pct),
      "book_imbalance_5m":float(setup.book_imbalance_5m),
      "normal_delta_ratio_5m":float(setup.normal_signed_flow_5m/setup.normal_total_flow_5m) if setup.normal_total_flow_5m else np.nan,
      "rpi_delta_ratio_confirmation_1m":float((conf.buy_qty_rpi-conf.sell_qty_rpi)/(conf.buy_qty_rpi+conf.sell_qty_rpi)) if conf.buy_qty_rpi+conf.sell_qty_rpi else np.nan,
      "rpi_share_confirmation_1m":float((conf.buy_qty_rpi+conf.sell_qty_rpi)/(conf.buy_qty_rpi+conf.sell_qty_rpi+conf.buy_qty_normal+conf.sell_qty_normal)) if (conf.buy_qty_rpi+conf.sell_qty_rpi+conf.buy_qty_normal+conf.sell_qty_normal)>0 else np.nan,
      "confirmation_normal_signed_flow":float(conf.normal_signed_flow),
      "confirmation_rpi_signed_flow":float(conf.rpi_signed_flow),
    }

if __name__=="__main__":main()
