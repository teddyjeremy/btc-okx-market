from __future__ import annotations
import argparse, json
from pathlib import Path
from datetime import datetime, timezone
import duckdb, numpy as np, pandas as pd

SOURCE_DEFAULT=Path("q3-source/q3_joined.parquet")
OUT=Path("research-output/5m-strategy-discovery")
OUT.mkdir(parents=True,exist_ok=True)
HORIZONS={"1m":60,"3m":180,"5m":300,"10m":600,"15m":900,"30m":1800,"45m":2700,"60m":3600,"90m":5400,"120m":7200,"180m":10800}
DEV_START=int(datetime(2026,10,1,tzinfo=timezone.utc).timestamp())
DEV_END=int(datetime(2026,10,21,tzinfo=timezone.utc).timestamp())
VAL_END=int(datetime(2026,11,1,tzinfo=timezone.utc).timestamp())

def build_bars(source):
    con=duckdb.connect()
    con.execute("SET memory_limit='5GB'")
    con.execute("SET threads=2")
    src=str(source.resolve()).replace("'","''")
    b=con.execute(f"""
      WITH raw AS (
        SELECT sec::BIGINT sec,mid::DOUBLE mid,spread_bps::DOUBLE spread_bps,
          bid_depth_5::DOUBLE bid_depth_5,ask_depth_5::DOUBLE ask_depth_5,
          buy_contracts::DOUBLE buy_contracts,sell_contracts::DOUBLE sell_contracts,
          signed_flow::DOUBLE signed_flow,total_flow::DOUBLE total_flow,
          trade_count::BIGINT trade_count,pressure_ratio::DOUBLE pressure_ratio,
          flow_imbalance::DOUBLE flow_imbalance,
          CAST(FLOOR(sec/300.0) AS BIGINT)*300 bar_start
        FROM read_parquet('{src}') WHERE mid>0 AND isfinite(mid)
      ),
      bars AS (
        SELECT bar_start,COUNT(*) observed_seconds,MIN(sec) first_observed_sec,MAX(sec) last_observed_sec,
          arg_min(mid,sec) open_mid,MAX(mid) high_mid,MIN(mid) low_mid,arg_max(mid,sec) close_mid,
          AVG(spread_bps) mean_spread_bps,AVG(bid_depth_5) mean_bid_depth_5,
          AVG(ask_depth_5) mean_ask_depth_5,SUM(buy_contracts) buy_contracts,
          SUM(sell_contracts) sell_contracts,SUM(signed_flow) signed_flow,
          SUM(total_flow) total_flow,SUM(trade_count) trade_count,
          AVG(pressure_ratio) mean_pressure_ratio,AVG(flow_imbalance) mean_second_flow_imbalance
        FROM raw GROUP BY bar_start
      )
      SELECT bars.*,entry.mid AS entry_mid,
        CASE WHEN bars.observed_seconds>=270 AND bars.last_observed_sec>=bars.bar_start+290
          AND bars.first_observed_sec<=bars.bar_start+10 THEN TRUE ELSE FALSE END coverage_ok
      FROM bars LEFT JOIN raw entry ON entry.sec=bars.bar_start+300
      ORDER BY bars.bar_start
    """).fetchdf()
    for label,seconds in HORIZONS.items():
        q=con.execute(f"""
          SELECT b.bar_start,x.mid exit_mid
          FROM (SELECT DISTINCT CAST(FLOOR(sec/300.0) AS BIGINT)*300 bar_start
                FROM read_parquet('{src}')) b
          LEFT JOIN read_parquet('{src}') x ON x.sec=b.bar_start+300+{seconds}
        """).fetchdf()
        b=b.merge(q,on="bar_start",how="left")
        b[f"fwd_{label}_bps"]=np.log(b.exit_mid/b.entry_mid)*10000
        b.drop(columns=["exit_mid"],inplace=True)
    con.close()
    return b

def add_features(d):
    # Exclude incomplete bars before calculating rolling features, then split the
    # series at every missing 5-minute interval so lookbacks never jump across gaps.
    x=d[d.coverage_ok & d.entry_mid.notna()].sort_values("bar_start").reset_index(drop=True).copy()
    x["segment_id"]=(x.bar_start.diff().ne(300)).cumsum()
    grouped=x.groupby("segment_id",sort=False)
    c,o,h,l=x.close_mid,x.open_mid,x.high_mid,x.low_mid
    x["bar_return_bps"]=np.log(c/grouped.close_mid.shift(1))*10000
    for n in [3,6,12,24]:
        x[f"momentum_{n}bars_bps"]=np.log(c/grouped.close_mid.shift(n))*10000
    x["bar_range_bps"]=(h-l)/c*10000
    x["body_bps"]=np.log(c/o)*10000
    x["body_to_range"]=(c-o)/(h-l).replace(0,np.nan)
    x["close_location"]=(c-l)/(h-l).replace(0,np.nan)
    def roll(col,n,op):
        return x.groupby("segment_id",sort=False)[col].transform(lambda s:getattr(s.rolling(n),op)())
    x["realized_vol_6bars"]=roll("bar_return_bps",6,"std")
    x["realized_vol_12bars"]=roll("bar_return_bps",12,"std")
    x["range_mean_6bars"]=roll("bar_range_bps",6,"mean")
    x["range_mean_12bars"]=roll("bar_range_bps",12,"mean")
    x["volume_z_12bars"]=(x.total_flow-roll("total_flow",12,"mean"))/roll("total_flow",12,"std")
    x["trade_count_z_12bars"]=(x.trade_count-roll("trade_count",12,"mean"))/roll("trade_count",12,"std")
    x["flow_imbalance"]=x.signed_flow/x.total_flow.replace(0,np.nan)
    for n in [3,6]:
        num=x.groupby("segment_id",sort=False).signed_flow.transform(lambda s:s.rolling(n).sum())
        den=x.groupby("segment_id",sort=False).total_flow.transform(lambda s:s.rolling(n).sum())
        x[f"flow_imbalance_{n}bars"]=num/den.replace(0,np.nan)
    flow3=x.groupby("segment_id",sort=False).signed_flow.transform(lambda s:s.rolling(3).sum())
    flow3prev=x.groupby("segment_id",sort=False).signed_flow.transform(lambda s:s.shift(3).rolling(3).sum())
    x["flow_change_3bars"]=flow3-flow3prev
    x["depth_imbalance"]=(x.mean_bid_depth_5-x.mean_ask_depth_5)/(x.mean_bid_depth_5+x.mean_ask_depth_5).replace(0,np.nan)
    x["depth_imbalance_change"]=x.depth_imbalance-grouped.depth_imbalance.shift(1)
    x["flow_to_opposing_depth"]=x.signed_flow.abs()/np.where(x.signed_flow>=0,x.mean_ask_depth_5,x.mean_bid_depth_5)
    absret=x.groupby("segment_id",sort=False).bar_return_bps.transform(lambda s:s.abs().rolling(6).sum())
    x["efficiency_6bars"]=x.momentum_6bars_bps.abs()/absret.replace(0,np.nan)
    x["bar_start_utc"]=pd.to_datetime(x.bar_start,unit="s",utc=True)
    x["utc_hour"]=x.bar_start_utc.dt.hour
    x["bars_in_segment"]=x.groupby("segment_id",sort=False).cumcount()+1
    x["eligible_bar"]=x.bars_in_segment.ge(25) & x.entry_mid.notna()
    return x

def add_multi_timeframe_features(df, source):
    """Attach only information available at each completed 5-minute decision time."""
    con=duckdb.connect()
    con.execute("SET memory_limit='3GB'")
    con.execute("SET threads=2")
    src=str(Path(source).resolve()).replace("'","''")
    minutes=con.execute(f"""
      SELECT CAST(FLOOR(sec/60.0)*60 AS BIGINT) minute_start,
        COUNT(*) observed_seconds, MIN(sec) first_sec, MAX(sec) last_sec,
        arg_min(mid,sec) open_mid, MAX(mid) high_mid, MIN(mid) low_mid,
        arg_max(mid,sec) close_mid, SUM(signed_flow) signed_flow,
        SUM(total_flow) total_flow, SUM(trade_count) trade_count
      FROM read_parquet('{src}')
      WHERE mid>0 AND isfinite(mid)
      GROUP BY 1 ORDER BY 1
    """).fetchdf()
    con.close()
    minutes=minutes[
      (minutes.observed_seconds>=50) &
      (minutes.first_sec<=minutes.minute_start+5) &
      (minutes.last_sec>=minutes.minute_start+54)
    ].copy()
    minutes["minute_return_bps"]=np.log(minutes.close_mid/minutes.open_mid)*10000
    minutes["minute_flow_imbalance"]=minutes.signed_flow/minutes.total_flow.replace(0,np.nan)
    minutes["parent_5m"]=((minutes.minute_start//300)*300).astype("int64")
    m1_rows=[]
    for parent,g in minutes.groupby("parent_5m",sort=True):
      g=g.sort_values("minute_start")
      expected=[parent+i*60 for i in range(5)]
      if g.minute_start.astype("int64").tolist()!=expected:
        continue
      total_ret=float(np.log(g.close_mid.iloc[-1]/g.open_mid.iloc[0])*10000)
      direction=np.sign(total_ret)
      m1_rows.append({
        "bar_start":int(parent),
        "m1_5m_return_bps":total_ret,
        "m1_flow_imbalance_5m":float(g.signed_flow.sum()/g.total_flow.sum()) if g.total_flow.sum() else np.nan,
        "m1_last_return_bps":float(g.minute_return_bps.iloc[-1]),
        "m1_last_flow_imbalance":float(g.minute_flow_imbalance.iloc[-1]),
        "m1_directional_consistency":float((np.sign(g.minute_return_bps)==direction).mean()) if direction else np.nan,
        "m1_last_minute_agrees":bool(np.sign(g.minute_return_bps.iloc[-1])==direction) if direction else False,
        "m1_minutes_valid":5
      })
    if m1_rows:
      df=df.merge(pd.DataFrame(m1_rows),on="bar_start",how="left")

    # Higher-timeframe candles are exposed only after their own close.
    base=df[df.coverage_ok].sort_values("bar_start").copy()
    left=df[["bar_start"]].copy()
    left["decision_time"]=left.bar_start+300
    left=left.sort_values("decision_time")
    for label,period_seconds,n_bars in [("15m",900,3),("1h",3600,12)]:
      work=base.copy()
      work["bucket_start"]=(work.bar_start//period_seconds)*period_seconds
      records=[]
      for bucket,g in work.groupby("bucket_start",sort=True):
        g=g.sort_values("bar_start")
        expected=[int(bucket)+i*300 for i in range(n_bars)]
        if g.bar_start.astype("int64").tolist()!=expected:
          continue
        op=float(g.open_mid.iloc[0]); cl=float(g.close_mid.iloc[-1])
        hi=float(g.high_mid.max()); lo=float(g.low_mid.min())
        records.append({
          "bucket_start":int(bucket),"completed_at":int(bucket)+period_seconds,
          "open":op,"high":hi,"low":lo,"close":cl,
          "return_bps":float(np.log(cl/op)*10000),
          "range_bps":float((hi-lo)/cl*10000),
          "body_to_range":float((cl-op)/(hi-lo)) if hi!=lo else np.nan,
          "close_location":float((cl-lo)/(hi-lo)) if hi!=lo else np.nan
        })
      htf=pd.DataFrame(records)
      if htf.empty:
        continue
      htf=htf.sort_values("completed_at").reset_index(drop=True)
      htf["segment_id"]=(htf.bucket_start.diff().ne(period_seconds)).cumsum()
      htf[f"{label}_trend_3period_bps"]=np.nan
      htf[f"{label}_volatility_8periods"]=np.nan
      for _,idx in htf.groupby("segment_id").groups.items():
        z=htf.loc[idx]
        htf.loc[idx,f"{label}_trend_3period_bps"]=np.log(z.close/z.close.shift(2))*10000
        htf.loc[idx,f"{label}_volatility_8periods"]=z.return_bps.rolling(8).std()
      right=htf[["completed_at","return_bps","range_bps","body_to_range","close_location",
                 f"{label}_trend_3period_bps",f"{label}_volatility_8periods"]].copy()
      right=right.rename(columns={
        "return_bps":f"htf_{label}_return_bps",
        "range_bps":f"htf_{label}_range_bps",
        "body_to_range":f"htf_{label}_body_to_range",
        "close_location":f"htf_{label}_close_location",
        f"{label}_trend_3period_bps":f"htf_{label}_trend_3period_bps",
        f"{label}_volatility_8periods":f"htf_{label}_volatility_8periods"
      }).sort_values("completed_at")
      merged=pd.merge_asof(left,right,left_on="decision_time",right_on="completed_at",direction="backward")
      cols=[c for c in merged.columns if c.startswith("htf_")]
      df=df.merge(merged[["bar_start"]+cols],on="bar_start",how="left")
    return df

def multi_timeframe_confirmation_scan(df):
    """Compare a 5m momentum signal with independently ablated 1m/15m/1h context."""
    dev=df[(df.bar_start>=DEV_START)&(df.bar_start<DEV_END)&df.eligible_bar]
    val=df[(df.bar_start>=DEV_END)&(df.bar_start<VAL_END)&df.eligible_bar]
    if dev.momentum_3bars_bps.notna().sum()<300:
      return pd.DataFrame()
    long_cut=float(dev.momentum_3bars_bps.quantile(.60))
    short_cut=float(dev.momentum_3bars_bps.quantile(.40))
    conditions={
      "5m_only_baseline":None,
      "plus_1m_direction_agreement":"m1_5m_return_bps",
      "plus_1m_final_minute_agreement":"m1_last_return_bps",
      "plus_1m_flow_agreement":"m1_flow_imbalance_5m",
      "plus_1m_final_minute_flow_agreement":"m1_last_flow_imbalance",
      "plus_1m_consistency_at_least_0_6":"M1_CONSIST_06",
      "plus_1m_consistency_at_least_0_8":"M1_CONSIST_08",
      "plus_15m_alignment":"htf_15m_return_bps",
      "plus_15m_trend_alignment":"htf_15m_trend_3period_bps",
      "plus_1h_alignment":"htf_1h_return_bps",
      "plus_1h_trend_alignment":"htf_1h_trend_3period_bps",
      "plus_15m_and_1h_alignment":"BOTH_HIGHER",
      "plus_15m_and_1h_trend_alignment":"BOTH_TRENDS",
      "plus_1m_15m_1h_alignment":"ALL",
      "plus_1m_flow_and_15m_1h_trend":"FLOW_AND_TRENDS"
    }
    rows=[]
    for split,part in [("development",dev),("later_period_validation_not_pristine",val)]:
      for direction,cut,sign in [("long",long_cut,1),("short",short_cut,-1)]:
        base=part[part.momentum_3bars_bps>=cut] if sign==1 else part[part.momentum_3bars_bps<=cut]
        for rule,col in conditions.items():
          z=base.copy()
          if col in ["m1_5m_return_bps","m1_last_return_bps","m1_flow_imbalance_5m","m1_last_flow_imbalance",
                     "htf_15m_return_bps","htf_15m_trend_3period_bps","htf_1h_return_bps","htf_1h_trend_3period_bps"]:
            z=z[z[col]*sign>0]
          elif col=="M1_CONSIST_06":
            z=z[z.m1_directional_consistency>=0.6]
          elif col=="M1_CONSIST_08":
            z=z[z.m1_directional_consistency>=0.8]
          elif col=="BOTH_HIGHER":
            z=z[(z.htf_15m_return_bps*sign>0)&(z.htf_1h_return_bps*sign>0)]
          elif col=="BOTH_TRENDS":
            z=z[(z.htf_15m_trend_3period_bps*sign>0)&(z.htf_1h_trend_3period_bps*sign>0)]
          elif col=="ALL":
            z=z[(z.m1_5m_return_bps*sign>0)&(z.htf_15m_return_bps*sign>0)&(z.htf_1h_return_bps*sign>0)]
          elif col=="FLOW_AND_TRENDS":
            z=z[(z.m1_flow_imbalance_5m*sign>0)&(z.htf_15m_trend_3period_bps*sign>0)&(z.htf_1h_trend_3period_bps*sign>0)]
          for hz in ["1m","3m","5m","10m","15m","30m","45m","60m","90m","120m","180m"]:
            outcome=f"fwd_{hz}_bps"
            vals=z[outcome].dropna()*sign
            if len(vals)==0: continue
            gains=vals[vals>0].sum()
            losses=-vals[vals<0].sum()
            rows.append({
              "split":split,"direction":direction,"filter_set":rule,"horizon":hz,
              "n":int(len(vals)),"signal_count_before_filter":int(base[outcome].notna().sum()),
              "directional_win_rate":float((vals>0).mean()),
              "mean_directional_return_bps":float(vals.mean()),
              "median_directional_return_bps":float(vals.median()),
              "mean_winner_bps":float(vals[vals>0].mean()) if (vals>0).any() else np.nan,
              "mean_loser_bps":float(vals[vals<0].mean()) if (vals<0).any() else np.nan,
              "gross_gain_to_loss_ratio":float(gains/losses) if losses>0 else np.nan,
              "long_momentum_cutoff_dev_q60_bps":long_cut,
              "short_momentum_cutoff_dev_q40_bps":short_cut
            })
    return pd.DataFrame(rows)

def scan(df):
    feats=["bar_return_bps","momentum_3bars_bps","momentum_6bars_bps","momentum_12bars_bps",
      "momentum_24bars_bps","bar_range_bps","body_bps","body_to_range","close_location",
      "realized_vol_6bars","realized_vol_12bars","range_mean_6bars","range_mean_12bars",
      "volume_z_12bars","trade_count_z_12bars","flow_imbalance","flow_imbalance_3bars",
      "flow_imbalance_6bars","flow_change_3bars","depth_imbalance","depth_imbalance_change",
      "flow_to_opposing_depth","mean_spread_bps","mean_pressure_ratio","efficiency_6bars","utc_hour",
      "m1_5m_return_bps","m1_flow_imbalance_5m","m1_last_return_bps","m1_last_flow_imbalance",
      "m1_directional_consistency","htf_15m_return_bps","htf_15m_trend_3period_bps",
      "htf_15m_range_bps","htf_15m_body_to_range","htf_15m_close_location",
      "htf_15m_volatility_8periods","htf_1h_return_bps","htf_1h_trend_3period_bps",
      "htf_1h_range_bps","htf_1h_body_to_range","htf_1h_close_location","htf_1h_volatility_8periods"]
    dev=df[(df.bar_start>=DEV_START)&(df.bar_start<DEV_END)&df.eligible_bar]
    val=df[(df.bar_start>=DEV_END)&(df.bar_start<VAL_END)&df.eligible_bar]
    rows=[]
    for f in feats:
      tr=dev[f].replace([np.inf,-np.inf],np.nan).dropna()
      if len(tr)<300: continue
      cuts=np.unique(tr.quantile([.2,.4,.6,.8]).to_numpy())
      if len(cuts)<3: continue
      for hz in HORIZONS:
        out=f"fwd_{hz}_bps"
        for split,part in [("development",dev),("later_period_validation_not_pristine",val)]:
          z=part[[f,out]].replace([np.inf,-np.inf],np.nan).dropna().copy()
          if z.empty: continue
          z["bucket"]=np.searchsorted(cuts,z[f].to_numpy(),side="right")+1
          for bucket,g in z.groupby("bucket"):
            r=g[out]
            rows.append({"feature":f,"horizon":hz,"split":split,"development_quantile_bucket":int(bucket),
              "n":len(g),"mean_forward_return_bps":r.mean(),"median_forward_return_bps":r.median(),
              "long_positive_rate":(r>0).mean(),"short_positive_rate":(r<0).mean(),
              "mean_abs_forward_return_bps":r.abs().mean()})
    detail=pd.DataFrame(rows); ranks=[]
    for (f,hz),g in detail.groupby(["feature","horizon"]):
      for split in ["development","later_period_validation_not_pristine"]:
        s=g[g.split==split].set_index("development_quantile_bucket")
        if 1 not in s.index or 5 not in s.index: continue
        ranks.append({"feature":f,"horizon":hz,"split":split,
          "q1_mean_return_bps":s.loc[1,"mean_forward_return_bps"],
          "q5_mean_return_bps":s.loc[5,"mean_forward_return_bps"],
          "q5_minus_q1_bps":s.loc[5,"mean_forward_return_bps"]-s.loc[1,"mean_forward_return_bps"],
          "q1_n":int(s.loc[1,"n"]),"q5_n":int(s.loc[5,"n"]),
          "q1_long_positive_rate":s.loc[1,"long_positive_rate"],
          "q5_long_positive_rate":s.loc[5,"long_positive_rate"],
          "q1_short_positive_rate":s.loc[1,"short_positive_rate"],
          "q5_short_positive_rate":s.loc[5,"short_positive_rate"]})
    return detail,pd.DataFrame(ranks)

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",default=str(SOURCE_DEFAULT));a=p.parse_args()
    src=Path(a.source)
    if not src.exists(): raise FileNotFoundError(f"Missing source artifact: {src}")
    print("BUILDING_5M_BARS",flush=True)
    df=add_features(build_bars(src))
    df=add_multi_timeframe_features(df,src)
    df.to_parquet(OUT/"five_minute_bars_and_features.parquet",index=False)
    detail,ranks=scan(df)
    mtf=multi_timeframe_confirmation_scan(df)
    mtf.to_csv(OUT/"multi_timeframe_confirmation_outcomes.csv",index=False)
    detail.to_csv(OUT/"feature_quantile_outcomes.csv",index=False)
    ranks.to_csv(OUT/"feature_horizon_rankings.csv",index=False)
    cov={"bars_total":len(df),"eligible_bars":int(df.eligible_bar.sum()),
      "development_eligible_bars":int(((df.bar_start>=DEV_START)&(df.bar_start<DEV_END)&df.eligible_bar).sum()),
      "later_period_eligible_bars":int(((df.bar_start>=DEV_END)&(df.bar_start<VAL_END)&df.eligible_bar).sum()),
      "first_bar_utc":str(df.bar_start_utc.min()),"last_bar_utc":str(df.bar_start_utc.max()),
      "development":"2026-10-01 through 2026-10-20 UTC",
      "later_period":"2026-10-21 through available trade coverage; previously inspected and NOT a pristine holdout",
      "bar_definition":"5-minute buckets from one-second order-book midpoint observations and aggregated trade activity. Eligible only with at least 270 observed seconds, near-complete bucket coverage and consecutive preceding bar.",
      "signal_timing":"Features use only completed 5-minute bars. Forward outcomes start from the next interval's first-second midpoint. Midpoint is a research reference, not a guaranteed fill.",
      "horizons_minutes":list(HORIZONS.keys()),"features_tested":sorted(detail.feature.unique().tolist()),
      "timeframe_design":{
        "primary":"5-minute completed candle; setup features are evaluated only at its close",
        "1m":"Five fully closed 1-minute bars inside each 5-minute candle; path return, taker-flow imbalance, final-minute return/flow and directional consistency",
        "15m":"Only completed 15-minute bars built from three contiguous completed 5-minute bars; merged backward as-of each 5-minute decision timestamp",
        "1h":"Only completed 1-hour bars built from twelve contiguous completed 5-minute bars; merged backward as-of each 5-minute decision timestamp",
        "anti_lookahead":"Higher-timeframe values become available only at their bucket close; no partial 15m/1h candle data is exposed to earlier 5m decisions",
        "ablation":"Compare 5m-only momentum with 1m, 15m and 1h filters individually and in combinations; cutoffs learned on development data only"
      },
      "multi_timeframe_output":"multi_timeframe_confirmation_outcomes.csv contains gross fixed-horizon midpoint diagnostics for a development-quantile 5m momentum signal and timeframe-filter ablations; it is not a complete trade backtest.",
      "limitations":["One instrument and one historical month; not sufficient to establish durable profitability.",
        "Later October segment was already inspected and is not an untouched holdout.",
        "Midpoint outcomes are not executable fills; no stops, targets, queue position or market impact in this discovery phase.",
        "OHLC is based on one-second midpoints, not exchange trade-price candles.",
        "Many feature/horizon combinations are scanned; strongest findings require multiple-testing controls and independent later data.",
        "Funding and open interest are excluded pending verified coverage/alignment."]}
    (OUT/"discovery_metadata.json").write_text(json.dumps(cov,indent=2))
    print("DISCOVERY_COMPLETE",flush=True);print(json.dumps(cov,indent=2),flush=True)
    if len(ranks):
      t=ranks[ranks.split=="development"].copy();t["abs_sep"]=t.q5_minus_q1_bps.abs()
      print(t.sort_values("abs_sep",ascending=False).head(30).to_string(index=False),flush=True)
if __name__=="__main__": main()
