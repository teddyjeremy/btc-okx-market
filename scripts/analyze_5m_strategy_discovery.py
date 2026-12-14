from __future__ import annotations
import argparse, json
from pathlib import Path
from datetime import datetime, timezone
import duckdb, numpy as np, pandas as pd

SOURCE_DEFAULT=Path("q3-source/q3_joined.parquet")
OUT=Path("research-output/5m-strategy-discovery")
OUT.mkdir(parents=True,exist_ok=True)
HORIZONS={"1m":60,"3m":180,"5m":300,"15m":900,"30m":1800,"60m":3600,"120m":7200,"180m":10800}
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
        b.drop(columns=["entry_mid","exit_mid"],inplace=True)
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

def scan(df):
    feats=["bar_return_bps","momentum_3bars_bps","momentum_6bars_bps","momentum_12bars_bps",
      "momentum_24bars_bps","bar_range_bps","body_bps","body_to_range","close_location",
      "realized_vol_6bars","realized_vol_12bars","range_mean_6bars","range_mean_12bars",
      "volume_z_12bars","trade_count_z_12bars","flow_imbalance","flow_imbalance_3bars",
      "flow_imbalance_6bars","flow_change_3bars","depth_imbalance","depth_imbalance_change",
      "flow_to_opposing_depth","mean_spread_bps","mean_pressure_ratio","efficiency_6bars","utc_hour"]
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
    df.to_parquet(OUT/"five_minute_bars_and_features.parquet",index=False)
    detail,ranks=scan(df)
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
