#!/usr/bin/env python3
"""Build an all-market-time, causal 5m BTC perpetual feature/outcome panel.

Input: EXP-0007 source artifact containing q3_joined.parquet (one-second
book/trade observations). Output: one row per complete 5m bar, independent of
the four frozen strategy candidates. Features use completed bars only; forward
outcomes are separate columns and must never be used as inputs.
"""
from __future__ import annotations
import io, json, os, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import duckdb
from huggingface_hub import hf_hub_download

ROOT = Path("research-output/exp0014-full-market-panel")
ROOT.mkdir(parents=True, exist_ok=True)
HF_REPO = "ndeda/btc-okx-market-data"
CACHE = Path("hf-cache"); CACHE.mkdir(exist_ok=True)
Q3_GLOB = Path("source-artifact")
EXTRA_STRESS_BPS = 2.0
HORIZONS = [1, 5, 15, 30, 60, 180]
SERIES = {
    "oi_1h": ("normalized/okx/rest/partial/open_interest_history_1H/2026/10/october_2026.parquet", 3_600_000),
    "oi_1d": ("normalized/okx/rest/open_interest_history_1Dutc/2026/10/october_2026.parquet", 86_400_000),
    "ls_accounts_1h": ("normalized/okx/rest/partial/long_short_contract_accounts_1H/2026/10/october_2026.parquet", 3_600_000),
    "ls_accounts_1d": ("normalized/okx/rest/long_short_contract_accounts_1Dutc/2026/10/october_2026.parquet", 86_400_000),
    "top_accounts_1h": ("normalized/okx/rest/partial/top_trader_account_ratio_1H/2026/10/october_2026.parquet", 3_600_000),
    "top_accounts_1d": ("normalized/okx/rest/top_trader_account_ratio_1Dutc/2026/10/october_2026.parquet", 86_400_000),
    "top_positions_1h": ("normalized/okx/rest/partial/top_trader_position_ratio_1H/2026/10/october_2026.parquet", 3_600_000),
    "top_positions_1d": ("normalized/okx/rest/top_trader_position_ratio_1Dutc/2026/10/october_2026.parquet", 86_400_000),
    "taker_contract_1h": ("normalized/okx/rest/partial/taker_volume_contract_specific_1H/2026/10/october_2026.parquet", 3_600_000),
    "taker_contract_1d": ("normalized/okx/rest/taker_volume_contract_specific_1Dutc/2026/10/october_2026.parquet", 86_400_000),
    "oi_volume_1d": ("normalized/okx/rest/contracts_open_interest_volume_1D/2026/10/october_2026.parquet", 86_400_000),
    "mark_1m": ("normalized/okx/rest/mark_price_1m/2026/10/october_2026.parquet", 60_000),
    "index_1m": ("normalized/okx/rest/index_price_1m/2026/10/october_2026.parquet", 60_000),
}
FUNDING_PATH = "raw/okx/funding/2026/10/BTC-USDT-SWAP-fundingrates-2026-10.zip"

def download(rel: str) -> Path:
    return Path(hf_hub_download(repo_id=HF_REPO, repo_type="dataset", filename=rel,
                                cache_dir=str(CACHE), token=os.getenv("HF_TOKEN") or None))

def read_series(rel: str) -> pd.DataFrame:
    d = pd.read_parquet(download(rel)).copy()
    if "ts" not in d:
        raise ValueError(f"{rel}: missing ts; columns={list(d.columns)}")
    d["ts_ms"] = pd.to_numeric(d["ts"], errors="coerce")
    d = d.dropna(subset=["ts_ms"]).sort_values("ts_ms").drop_duplicates("ts_ms")
    for c in d.columns:
        if c not in ("ts", "ts_ms"):
            d[c] = pd.to_numeric(d[c], errors="coerce")
    return d

def attach_asof(left: pd.DataFrame, right: pd.DataFrame, prefix: str, lag_ms: int,
                columns: list[str] | None = None) -> tuple[pd.DataFrame, int]:
    if right.empty:
        return left, 0
    keep = ["ts_ms"] + [c for c in (columns or list(right.columns)) if c in right and c != "ts_ms"]
    r = right[keep].copy()
    r = r.rename(columns={c: f"{prefix}_{c}" for c in r.columns if c != "ts_ms"}).sort_values("ts_ms")
    x = left.copy()
    x["_cutoff"] = x["close_ms"] - lag_ms
    x = pd.merge_asof(x.sort_values("_cutoff"), r, left_on="_cutoff", right_on="ts_ms",
                      direction="backward", allow_exact_matches=True)
    matched = int(x["ts_ms"].notna().sum())
    x = x.drop(columns=["_cutoff", "ts_ms"], errors="ignore").sort_values("close_ms")
    return x, matched

def funding_series():
    p = download(FUNDING_PATH)
    frames, schema = [], {"archive": FUNDING_PATH, "members": []}
    with zipfile.ZipFile(p) as z:
        for name in z.namelist():
            if name.endswith("/"):
                continue
            try:
                f = pd.read_csv(io.BytesIO(z.read(name)))
                schema["members"].append({"name": name, "rows": len(f), "columns": list(f.columns)})
                frames.append(f)
            except Exception as exc:
                schema["members"].append({"name": name, "error": str(exc)})
    if not frames:
        schema["status"] = "no_readable_csv"
        return pd.DataFrame(), schema
    f = pd.concat(frames, ignore_index=True)
    lower = {str(c).lower(): c for c in f.columns}
    tc = next((lower[k] for k in ("fundingtime", "funding_time", "ts", "timestamp", "time") if k in lower), None)
    rc = next((lower[k] for k in ("realizedrate", "fundingrate", "funding_rate", "rate") if k in lower), None)
    if not tc or not rc:
        schema["status"] = "schema_unrecognized"
        schema["columns"] = list(f.columns)
        return pd.DataFrame(), schema
    f["ts_ms"] = pd.to_numeric(f[tc], errors="coerce")
    f["rate"] = pd.to_numeric(f[rc], errors="coerce")
    f = f.dropna(subset=["ts_ms", "rate"]).sort_values("ts_ms").drop_duplicates("ts_ms")
    schema.update({"status":"parsed", "time_column":tc, "rate_column":rc,
                   "rate_semantics":"realized_rate" if "realized" in rc.lower() else "funding_rate",
                   "rows":len(f)})
    return f[["ts_ms","rate"]], schema

def make_bars(con: duckdb.DuckDBPyConnection, source: str, seconds: int, name: str) -> pd.DataFrame:
    # q3_joined has one row per observed exchange second; require every second
    # in the interval so no candle silently spans a data gap.
    query = f"""
      SELECT CAST(FLOOR(sec/{seconds}.0) AS BIGINT)*{seconds} AS bucket_sec,
        COUNT(*) AS n_seconds, MIN(sec) AS first_sec, MAX(sec) AS last_sec,
        FIRST(mid ORDER BY sec) AS open, MAX(mid) AS high, MIN(mid) AS low,
        LAST(mid ORDER BY sec) AS close,
        AVG(spread_bps) AS spread_bps_avg, LAST(spread_bps ORDER BY sec) AS spread_bps,
        SUM(signed_flow) AS signed_flow, SUM(total_flow) AS total_flow,
        SUM(trade_count) AS trade_count,
        AVG(bid_depth_1) AS bid_depth_1_avg, AVG(ask_depth_1) AS ask_depth_1_avg,
        AVG(bid_depth_5) AS bid_depth_5_avg, AVG(ask_depth_5) AS ask_depth_5_avg,
        AVG(bid_depth_10) AS bid_depth_10_avg, AVG(ask_depth_10) AS ask_depth_10_avg,
        AVG(bid_depth_20) AS bid_depth_20_avg, AVG(ask_depth_20) AS ask_depth_20_avg,
        AVG(bid_depth_50) AS bid_depth_50_avg, AVG(ask_depth_50) AS ask_depth_50_avg,
        LAST(bid_depth_1 ORDER BY sec) AS bid_depth_1,
        LAST(ask_depth_1 ORDER BY sec) AS ask_depth_1,
        LAST(bid_depth_5 ORDER BY sec) AS bid_depth_5,
        LAST(ask_depth_5 ORDER BY sec) AS ask_depth_5,
        LAST(bid_depth_10 ORDER BY sec) AS bid_depth_10,
        LAST(ask_depth_10 ORDER BY sec) AS ask_depth_10,
        LAST(bid_depth_20 ORDER BY sec) AS bid_depth_20,
        LAST(ask_depth_20 ORDER BY sec) AS ask_depth_20,
        LAST(bid_depth_50 ORDER BY sec) AS bid_depth_50,
        LAST(ask_depth_50 ORDER BY sec) AS ask_depth_50,
        LAST(bid_depth_1bps ORDER BY sec) AS bid_depth_1bps,
        LAST(ask_depth_1bps ORDER BY sec) AS ask_depth_1bps,
        LAST(bid_depth_2bps ORDER BY sec) AS bid_depth_2bps,
        LAST(ask_depth_2bps ORDER BY sec) AS ask_depth_2bps,
        LAST(bid_depth_5bps ORDER BY sec) AS bid_depth_5bps,
        LAST(ask_depth_5bps ORDER BY sec) AS ask_depth_5bps,
        LAST(bid_depth_10bps ORDER BY sec) AS bid_depth_10bps,
        LAST(ask_depth_10bps ORDER BY sec) AS ask_depth_10bps,
        LAST(book_imbalance_1 ORDER BY sec) AS book_imbalance_1,
        LAST(book_imbalance_5 ORDER BY sec) AS book_imbalance_5,
        LAST(book_imbalance_10 ORDER BY sec) AS book_imbalance_10,
        LAST(book_imbalance_20 ORDER BY sec) AS book_imbalance_20,
        LAST(book_imbalance_50 ORDER BY sec) AS book_imbalance_50,
        LAST(book_imbalance_1bps ORDER BY sec) AS book_imbalance_1bps,
        LAST(book_imbalance_2bps ORDER BY sec) AS book_imbalance_2bps,
        LAST(book_imbalance_5bps ORDER BY sec) AS book_imbalance_5bps,
        LAST(book_imbalance_10bps ORDER BY sec) AS book_imbalance_10bps,
        LAST(microprice_basis_bps ORDER BY sec) AS microprice_basis_bps,
        LAST(opposing_depth_5 ORDER BY sec) AS opposing_depth_5,
        LAST(pressure_ratio ORDER BY sec) AS pressure_ratio,
        LAST(persistent_3s ORDER BY sec) AS persistent_3s,
        LAST(escalating_3s ORDER BY sec) AS escalating_3s
      FROM read_parquet('{source}')
      GROUP BY bucket_sec
      HAVING COUNT(*)={seconds} AND MIN(sec)=bucket_sec AND MAX(sec)=bucket_sec+{seconds-1}
      ORDER BY bucket_sec
    """
    d = con.execute(query).fetchdf()
    d["open_ms"] = d.bucket_sec.astype("int64") * 1000
    d["close_ms"] = (d.bucket_sec.astype("int64") + seconds) * 1000
    d["timeframe"] = name
    return d

def add_features(d: pd.DataFrame, seconds: int, prefix: str) -> pd.DataFrame:
    x = d.sort_values("close_ms").copy()
    # Segment boundaries prevent rolling/lag indicators from bridging missing bars.
    x["segment"] = (x.close_ms.diff().fillna(seconds*1000) != seconds*1000).cumsum()
    parts=[]
    for _, g in x.groupby("segment", sort=False):
        g=g.copy()
        close=g.close.astype(float); high=g.high.astype(float); low=g.low.astype(float)
        prev=close.shift(1)
        g[f"{prefix}_ret_1_bps"] = np.log(close/prev)*10000
        for n in (2,3,6,12,24,48):
            g[f"{prefix}_ret_{n}_bars_bps"] = np.log(close/close.shift(n))*10000
        for n in (9,21,50):
            ema=close.ewm(span=n,adjust=False,min_periods=n).mean()
            g[f"{prefix}_ema_{n}_dist_bps"]=(close/ema-1)*10000
        delta=close.diff()
        gain=delta.clip(lower=0).rolling(14,min_periods=14).mean()
        loss=(-delta.clip(upper=0)).rolling(14,min_periods=14).mean()
        rs=gain/loss.replace(0,np.nan)
        g[f"{prefix}_rsi_14"]=100-(100/(1+rs))
        tr=pd.concat([(high-low),(high-prev).abs(),(low-prev).abs()],axis=1).max(axis=1)
        atr=tr.rolling(14,min_periods=14).mean()
        g[f"{prefix}_atr_14_bps"]=atr/close*10000
        logret=np.log(close/prev)
        for n in (12,24,48):
            g[f"{prefix}_realized_vol_{n}_bars_bps"]=np.sqrt((logret**2).rolling(n,min_periods=n).sum())*10000
        rng=(high-low).replace(0,np.nan)
        g[f"{prefix}_body_to_range"]=(close-g.open)/rng
        g[f"{prefix}_upper_wick_to_range"]=(high-np.maximum(g.open,close))/rng
        g[f"{prefix}_lower_wick_to_range"]=(np.minimum(g.open,close)-low)/rng
        g[f"{prefix}_close_location"]=(close-low)/rng
        for n in (12,24,48):
            rh=high.rolling(n,min_periods=n).max(); rl=low.rolling(n,min_periods=n).min()
            g[f"{prefix}_range_position_{n}"]=(close-rl)/(rh-rl).replace(0,np.nan)
            g[f"{prefix}_range_width_{n}_bps"]=(rh-rl)/close*10000
            g[f"{prefix}_trend_efficiency_{n}"]=(close/close.shift(n)-1).abs() / close.pct_change().abs().rolling(n,min_periods=n).sum().replace(0,np.nan)
        for n in (20,50):
            mu=g.total_flow.rolling(n,min_periods=n).mean()
            sd=g.total_flow.rolling(n,min_periods=n).std()
            g[f"{prefix}_flow_z_{n}"]=(g.total_flow-mu)/sd.replace(0,np.nan)
            tm=g.trade_count.rolling(n,min_periods=n).mean()
            ts=g.trade_count.rolling(n,min_periods=n).std()
            g[f"{prefix}_trade_count_z_{n}"]=(g.trade_count-tm)/ts.replace(0,np.nan)
        for n in (1,3,6,12):
            sf=g.signed_flow.rolling(n,min_periods=n).sum()
            tf=g.total_flow.rolling(n,min_periods=n).sum()
            g[f"{prefix}_signed_flow_{n}_bars"]=sf
            g[f"{prefix}_flow_imbalance_{n}_bars"]=sf/tf.replace(0,np.nan)
        g[f"{prefix}_cvd_change_12_bars"]=g.signed_flow.rolling(12,min_periods=12).sum()
        g[f"{prefix}_cvd_change_48_bars"]=g.signed_flow.rolling(48,min_periods=48).sum()
        g[f"{prefix}_flow_per_range"]=g.signed_flow.abs()/((high-low)/close*10000).replace(0,np.nan)
        for n in (1,5,10,20,50):
            bid=g[f"bid_depth_{n}_avg"]; ask=g[f"ask_depth_{n}_avg"]
            g[f"{prefix}_book_imbalance_{n}_avg"]=(bid-ask)/(bid+ask).replace(0,np.nan)
        for n in (1,3,6):
            for side in ("bid","ask"):
                col=f"{side}_depth_10_avg"
                g[f"{prefix}_{col}_change_{n}_bars"]=g[col].pct_change(n)*100
        g[f"{prefix}_spread_z_20"]=(g.spread_bps-g.spread_bps.rolling(20,min_periods=20).mean())/g.spread_bps.rolling(20,min_periods=20).std().replace(0,np.nan)
        opposing = pd.Series(np.where(g.signed_flow>0,g.ask_depth_5_avg,g.bid_depth_5_avg), index=g.index).replace(0,np.nan)
        g[f"{prefix}_flow_depth_pressure"]=g.signed_flow.abs()/opposing
        parts.append(g)
    return pd.concat(parts,ignore_index=True).drop(columns=["segment"],errors="ignore")

def add_forward_outcomes(panel: pd.DataFrame, one: pd.DataFrame) -> pd.DataFrame:
    x=panel.sort_values("close_ms").copy()
    m=one.sort_values("close_ms").reset_index(drop=True)
    times=m.close_ms.to_numpy(dtype=np.int64)
    entry_idx=np.searchsorted(times,x.close_ms.to_numpy(dtype=np.int64),side="right")
    x["entry_mid"]=x.close.astype(float)
    x["entry_spread_bps"]=x.spread_bps.astype(float)
    x["entry_long_ask_est"]=x.entry_mid*(1+x.entry_spread_bps/20000)
    x["entry_short_bid_est"]=x.entry_mid*(1-x.entry_spread_bps/20000)
    for h in HORIZONS:
        ret_l=[]; ret_s=[]; mfe_l=[]; mae_l=[]; mfe_s=[]; mae_s=[]; valid=[]
        for i,ix in enumerate(entry_idx):
            end=ix+h
            if ix>=len(m) or end>len(m):
                ret_l.append(np.nan); ret_s.append(np.nan); mfe_l.append(np.nan); mae_l.append(np.nan); mfe_s.append(np.nan); mae_s.append(np.nan); valid.append(False); continue
            path=m.iloc[ix:end]
            # Require a contiguous minute path from the first future close through horizon.
            ok=(len(path)==h and path.close_ms.iloc[0]==int(x.close_ms.iloc[i])+60_000
                and path.close_ms.iloc[-1]==int(x.close_ms.iloc[i])+h*60_000
                and path.close_ms.diff().dropna().eq(60_000).all())
            if not ok:
                ret_l.append(np.nan); ret_s.append(np.nan); mfe_l.append(np.nan); mae_l.append(np.nan); mfe_s.append(np.nan); mae_s.append(np.nan); valid.append(False); continue
            exit_mid=float(path.close.iloc[-1]); exit_spread=float(path.spread_bps.iloc[-1])
            exit_bid=exit_mid*(1-exit_spread/20000); exit_ask=exit_mid*(1+exit_spread/20000)
            ret_l.append((exit_bid/x.entry_long_ask_est.iloc[i]-1)*10000)
            ret_s.append((x.entry_short_bid_est.iloc[i]/exit_ask-1)*10000)
            hi=float(path.high.max()); lo=float(path.low.min()); ent=float(x.entry_mid.iloc[i])
            mfe_l.append((hi/ent-1)*10000); mae_l.append((lo/ent-1)*10000)
            mfe_s.append((ent/lo-1)*10000); mae_s.append((ent/hi-1)*10000)
            valid.append(True)
        x[f"long_exec_mid_net_{h}m_bps"]=ret_l
        x[f"short_exec_mid_net_{h}m_bps"]=ret_s
        x[f"long_mfe_{h}m_bps"]=mfe_l; x[f"long_mae_{h}m_bps"]=mae_l
        x[f"short_mfe_{h}m_bps"]=mfe_s; x[f"short_mae_{h}m_bps"]=mae_s
        x[f"long_exec_plus_2bps_stress_{h}m_bps"]=x[f"long_exec_mid_net_{h}m_bps"]-EXTRA_STRESS_BPS
        x[f"short_exec_plus_2bps_stress_{h}m_bps"]=x[f"short_exec_mid_net_{h}m_bps"]-EXTRA_STRESS_BPS
        x[f"forward_path_valid_{h}m"]=valid
    return x

def main():
    files=list(Q3_GLOB.rglob("q3_joined.parquet"))
    if not files:
        raise FileNotFoundError("Could not find q3_joined.parquet under source-artifact/")
    source=str(files[0].resolve()).replace("'","''")
    con=duckdb.connect()
    con.execute("SET memory_limit='5GB'")
    con.execute("SET threads=2")
    print("SOURCE",source,flush=True)
    timeframes={60:"1m",300:"5m",900:"15m",3600:"1h",14400:"4h"}
    bars={}
    for seconds,name in timeframes.items():
        print("AGGREGATE",name,flush=True)
        raw=make_bars(con,source,seconds,name)
        print("COMPLETE_BARS",name,len(raw),flush=True)
        bars[name]=add_features(raw,seconds,name)
    panel=bars["5m"].copy()
    # Backward as-of join: only the most recently completed bar at/before 5m close.
    for tf in ("1m","15m","1h","4h"):
        cols=[c for c in bars[tf].columns if c not in ("bucket_sec","open_ms","close_ms","timeframe","n_seconds","first_sec","last_sec")]
        right=bars[tf][["close_ms"]+cols].copy()
        right=right.rename(columns={c:f"{tf}_{c}" for c in right.columns if c!="close_ms"})
        panel=pd.merge_asof(panel.sort_values("close_ms"),right.sort_values("close_ms"),
                            on="close_ms",direction="backward",allow_exact_matches=True)
    coverage={}
    # Hourly OI/positioning/taker feeds are joined with a one-hour publication lag.
    # Daily feeds are joined with a conservative 24-hour lag.
    specs={
      "oi_1h":(["oi_contracts","oi_ccy","oi_usd"],3600000),
      "oi_1d":(["oi_contracts","oi_ccy","oi_usd"],86400000),
      "ls_accounts_1h":(["long_short_account_ratio"],3600000),
      "ls_accounts_1d":(["long_short_account_ratio"],86400000),
      "top_accounts_1h":(["top_trader_long_short_account_ratio"],3600000),
      "top_accounts_1d":(["top_trader_long_short_account_ratio"],86400000),
      "top_positions_1h":(["top_trader_long_short_position_ratio"],3600000),
      "top_positions_1d":(["top_trader_long_short_position_ratio"],86400000),
      "taker_contract_1h":(["buy_volume","sell_volume"],3600000),
      "taker_contract_1d":(["buy_volume","sell_volume"],86400000),
      "oi_volume_1d":(["oi_usd","volume_usd"],86400000),
    }
    for key,(cols,lag) in specs.items():
        rel,_=SERIES[key]
        d=read_series(rel)
        if "buy_volume" in d and "sell_volume" in d:
            d["taker_buy_sell_ratio"]=d.buy_volume/d.sell_volume.replace(0,np.nan)
            d["taker_signed_volume"]=d.buy_volume-d.sell_volume
            cols=cols+["taker_buy_sell_ratio","taker_signed_volume"]
        if "oi_contracts" in d:
            for n in (1,4,12,24):
                d[f"oi_contracts_pct_change_{n}"]=d.oi_contracts.pct_change(n)*100
            cols=cols+[f"oi_contracts_pct_change_{n}" for n in (1,4,12,24)]
        if "oi_usd" in d:
            for n in (1,3,7):
                d[f"oi_usd_pct_change_{n}"]=d.oi_usd.pct_change(n)*100
            cols=cols+[f"oi_usd_pct_change_{n}" for n in (1,3,7)]
        panel,n=attach_asof(panel,d,key,lag,cols)
        coverage[key]={"source_rows":len(d),"matched_panel_rows":n,"coverage":n/len(panel) if len(panel) else None}
    mark=read_series(SERIES["mark_1m"][0]); index=read_series(SERIES["index_1m"][0])
    if "close" in mark and "close" in index:
        p=mark[["ts_ms","close"]].rename(columns={"close":"mark_close"}).merge(
          index[["ts_ms","close"]].rename(columns={"close":"index_close"}),on="ts_ms",how="inner")
        p["mark_index_premium_bps"]=(p.mark_close/p.index_close-1)*10000
        panel,n=attach_asof(panel,p,"mark_index",60000,["mark_close","index_close","mark_index_premium_bps"])
        coverage["mark_index"]={"source_rows":len(p),"matched_panel_rows":n,"coverage":n/len(panel)}
    funding,schema=funding_series()
    (ROOT/"funding_archive_schema.json").write_text(json.dumps(schema,indent=2))
    if not funding.empty:
        panel,n=attach_asof(panel,funding,"funding",1,["rate"])
        coverage["funding"]={"source_rows":len(funding),"matched_panel_rows":n,"coverage":n/len(panel),
                             "semantics":schema.get("rate_semantics")}
    # Explicit cross-cohort divergences and price/OI states are computed only
    # after causal, lagged context feeds have been attached.
    def first_existing(frame, candidates):
        return next((c for c in candidates if c in frame.columns), None)
    all_acct_h = first_existing(panel, ["ls_accounts_1h_long_short_account_ratio"])
    top_acct_h = first_existing(panel, ["top_accounts_1h_top_trader_long_short_account_ratio"])
    top_pos_h = first_existing(panel, ["top_positions_1h_top_trader_long_short_position_ratio"])
    all_acct_d = first_existing(panel, ["ls_accounts_1d_long_short_account_ratio"])
    top_acct_d = first_existing(panel, ["top_accounts_1d_top_trader_long_short_account_ratio"])
    top_pos_d = first_existing(panel, ["top_positions_1d_top_trader_long_short_position_ratio"])
    if all_acct_h and top_acct_h:
        panel["positioning_top_vs_all_accounts_1h"] = panel[top_acct_h] - panel[all_acct_h]
    if top_pos_h and top_acct_h:
        panel["positioning_top_position_vs_top_account_1h"] = panel[top_pos_h] - panel[top_acct_h]
    if all_acct_d and top_acct_d:
        panel["positioning_top_vs_all_accounts_1d"] = panel[top_acct_d] - panel[all_acct_d]
    if top_pos_d and top_acct_d:
        panel["positioning_top_position_vs_top_account_1d"] = panel[top_pos_d] - panel[top_acct_d]
    for oi_prefix in ("oi_1h", "oi_1d"):
        for base in ("oi_contracts_pct_change_1", "oi_usd_pct_change_1"):
            col=f"{oi_prefix}_{base}"
            if col in panel:
                panel[f"{col}_acceleration"] = panel[col].diff()
    price_1h = "5m_ret_12_bars_bps"
    oi_1h = "oi_1h_oi_contracts_pct_change_1"
    if price_1h in panel and oi_1h in panel:
        p_up=panel[price_1h] > 0
        oi_up=panel[oi_1h] > 0
        panel["price_oi_state_1h"] = np.select(
            [p_up & oi_up, p_up & ~oi_up, ~p_up & oi_up, ~p_up & ~oi_up],
            ["price_up_oi_up", "price_up_oi_down", "price_down_oi_up", "price_down_oi_down"],
            default=None)
    for prefix in ("taker_contract_1h", "taker_contract_1d"):
        buy=f"{prefix}_buy_volume"; sell=f"{prefix}_sell_volume"
        if buy in panel and sell in panel:
            panel[f"{prefix}_buy_share"] = panel[buy] / (panel[buy]+panel[sell]).replace(0,np.nan)
            panel[f"{prefix}_sell_share"] = panel[sell] / (panel[buy]+panel[sell]).replace(0,np.nan)
    # Keep the 5m market-time panel independent of any strategy candidate selection.
    panel=add_forward_outcomes(panel,bars["1m"])
    out=ROOT/"btc_5m_full_market_time_panel.parquet"
    panel.to_parquet(out,index=False,compression="zstd")
    # Small coverage table and metadata make missingness and temporal boundaries explicit.
    pd.DataFrame([{"feature":k,**v} for k,v in coverage.items()]).to_csv(ROOT/"context_feed_coverage.csv",index=False)
    metadata={
      "experiment":"EXP-0014",
      "instrument":"OKX BTC-USDT-SWAP",
      "source_artifact_run_id":49487211487,
      "source_file":str(files[0]),
      "source_window_utc":{"scheduled_start":"2026-10-01T00:00:00Z","scheduled_end_exclusive":"2026-11-01T00:00:00Z",
                           "known_trade_coverage_end":"2026-10-31T15:59:59.878Z"},
      "bars":{k:{"rows":len(v),"first_close_utc":pd.to_datetime(v.close_ms.min(),unit="ms",utc=True).isoformat() if len(v) else None,
                 "last_close_utc":pd.to_datetime(v.close_ms.max(),unit="ms",utc=True).isoformat() if len(v) else None}
              for k,v in bars.items()},
      "panel_rows":len(panel),
      "panel_first_close_utc":pd.to_datetime(panel.close_ms.min(),unit="ms",utc=True).isoformat() if len(panel) else None,
      "panel_last_close_utc":pd.to_datetime(panel.close_ms.max(),unit="ms",utc=True).isoformat() if len(panel) else None,
      "feature_count":len(panel.columns),
      "forward_horizons_minutes":HORIZONS,
      "execution_assumptions":"Entry and exit estimated using half the observed 5m close spread; subtract an additional 2 bps in stress columns. Fees and funding cashflows are not included in these forward outcome columns.",
      "mfe_mae":"Computed from future 1m midpoint OHLC; not executable fill paths.",
      "higher_timeframe_join":"Backward as-of on completed bar close timestamps; no forward fill.",
      "hourly_context_lag_ms":3600000,
      "daily_context_lag_ms":86400000,
      "mark_index_lag_ms":60000,
      "funding_archive":schema,
      "context_coverage":coverage,
      "important_caveats":["This is a one-month single-venue panel, not independent out-of-sample validation.",
        "The final eight hours of October 31 lack trade coverage and should not be treated as zero activity.",
        "One-second midpoint OHLC is not exchange trade OHLC.",
        "Spread-based executable prices are approximations; depth-aware slippage, fees, queue priority and partial fills are not modeled.",
        "Hourly and daily OI/positioning feeds are partial and use conservative lags.",
        "Funding cashflow semantics remain provisional and are not included in forward outcome columns."]}
    (ROOT/"metadata.json").write_text(json.dumps(metadata,indent=2,default=str))
    print(json.dumps({"panel_rows":len(panel),"columns":len(panel.columns),"output":str(out),"coverage":coverage},indent=2),flush=True)

if __name__=="__main__":
    main()
