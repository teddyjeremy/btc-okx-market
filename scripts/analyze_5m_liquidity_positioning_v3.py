from __future__ import annotations
# EXP-0007 v3: prior-second context, expanded-book source and duplicate-second exclusion.
# Source artifact default: completed expanded Q3 rebuild run 49487211487.
import json, os, zipfile, io
from pathlib import Path
import numpy as np
import pandas as pd
import duckdb
from huggingface_hub import hf_hub_download

HF_REPO = "ndeda/btc-okx-market-data"
ROOT = Path("research-output/5m-market-context")
ROOT.mkdir(parents=True, exist_ok=True)
Q3_BOOK = Path("research-output/q3-price-acceleration/q3_joined.parquet")
CANDIDATE_DIR = Path("candidate-replay")
LEDGER = CANDIDATE_DIR / "candidate_trade_ledger.parquet"
SIGNALS = CANDIDATE_DIR / "candidate_signal_events.csv"
CACHE = Path("hf-cache")
CACHE.mkdir(exist_ok=True)
EXTRA_COST_BPS = 2.0

FILES = {
    "oi_hourly": "normalized/okx/rest/partial/open_interest_history_1H/2026/10/october_2026.parquet",
    "oi_daily": "normalized/okx/rest/open_interest_history_1Dutc/2026/10/october_2026.parquet",
    "contracts_oi_volume_daily": "normalized/okx/rest/contracts_open_interest_volume_1D/2026/10/october_2026.parquet",
    "taker_contract_hourly": "normalized/okx/rest/partial/taker_volume_contract_specific_1H/2026/10/october_2026.parquet",
    "taker_contract_daily": "normalized/okx/rest/taker_volume_contract_specific_1Dutc/2026/10/october_2026.parquet",
    "long_short_accounts_hourly": "normalized/okx/rest/partial/long_short_contract_accounts_1H/2026/10/october_2026.parquet",
    "long_short_accounts_daily": "normalized/okx/rest/long_short_contract_accounts_1Dutc/2026/10/october_2026.parquet",
    "top_trader_accounts_hourly": "normalized/okx/rest/partial/top_trader_account_ratio_1H/2026/10/october_2026.parquet",
    "top_trader_accounts_daily": "normalized/okx/rest/top_trader_account_ratio_1Dutc/2026/10/october_2026.parquet",
    "top_trader_positions_hourly": "normalized/okx/rest/partial/top_trader_position_ratio_1H/2026/10/october_2026.parquet",
    "top_trader_positions_daily": "normalized/okx/rest/top_trader_position_ratio_1Dutc/2026/10/october_2026.parquet",
    "taker_volume_btc_daily": "normalized/okx/rest/taker_volume_contracts_1D/2026/10/october_2026.parquet",
    "mark_price_1m": "normalized/okx/rest/mark_price_1m/2026/10/october_2026.parquet",
    "index_price_1m": "normalized/okx/rest/index_price_1m/2026/10/october_2026.parquet",
}
FUNDING_PATH = "raw/okx/funding/2026/10/BTC-USDT-SWAP-fundingrates-2026-10.zip"

def download(rel: str) -> Path:
    return Path(hf_hub_download(repo_id=HF_REPO, repo_type="dataset", filename=rel,
                                cache_dir=str(CACHE), token=os.getenv("HF_TOKEN") or None))

def read_series(name: str, rel: str):
    p = download(rel)
    d = pd.read_parquet(p)
    if "ts" not in d.columns:
        raise ValueError(f"{name}: missing ts; columns={list(d.columns)}")
    d = d.copy()
    d["ts_ms"] = pd.to_numeric(d["ts"], errors="coerce")
    d = d.dropna(subset=["ts_ms"]).sort_values("ts_ms").drop_duplicates("ts_ms")
    for col in d.columns:
        if col not in ("ts", "ts_ms"):
            d[col] = pd.to_numeric(d[col], errors="coerce")
    d["ts_utc"] = pd.to_datetime(d["ts_ms"], unit="ms", utc=True)
    return d

def add_changes(df, cols, lags):
    d = df.sort_values("ts_ms").copy()
    for col in cols:
        if col not in d.columns:
            continue
        for lag in lags:
            d[f"{col}_pct_change_{lag}"] = d[col].pct_change(lag) * 100.0
            d[f"{col}_change_{lag}"] = d[col].diff(lag)
    return d

def asof_attach(left, right, prefix, lag_ms, cols=None):
    if right is None or right.empty:
        return left
    use = right.copy()
    if cols is not None:
        keep = ["ts_ms"] + [c for c in cols if c in use.columns]
        use = use[keep]
    rename = {c: f"{prefix}_{c}" for c in use.columns if c != "ts_ms"}
    use = use.rename(columns=rename).sort_values("ts_ms")
    x = left.copy()
    x["_join_cutoff_ms"] = x["entry_ms"] - lag_ms
    x["_row_order"] = np.arange(len(x))
    x = pd.merge_asof(x.sort_values("_join_cutoff_ms"),
                      use, left_on="_join_cutoff_ms", right_on="ts_ms",
                      direction="backward", allow_exact_matches=True)
    x = x.sort_values("_row_order").drop(columns=["_join_cutoff_ms", "_row_order", "ts_ms"], errors="ignore")
    return x

def read_funding():
    p = download(FUNDING_PATH)
    schema = {"archive": FUNDING_PATH, "members": [], "status": "unread"}
    frames = []
    with zipfile.ZipFile(p) as zf:
        for name in zf.namelist():
            if name.endswith("/"):
                continue
            raw = zf.read(name)
            try:
                frame = pd.read_csv(io.BytesIO(raw))
                schema["members"].append({"name": name, "rows": int(len(frame)), "columns": list(frame.columns)})
                frames.append(frame)
            except Exception as exc:
                schema["members"].append({"name": name, "error": f"{type(exc).__name__}: {exc}"})
    if not frames:
        schema["status"] = "no_readable_csv"
        return pd.DataFrame(), schema
    f = pd.concat(frames, ignore_index=True)
    lower = {str(c).lower(): c for c in f.columns}
    time_col = next((lower[k] for k in ("fundingtime", "funding_time", "ts", "timestamp", "time") if k in lower), None)
    rate_col = next((lower[k] for k in ("realizedrate", "fundingrate", "funding_rate", "rate") if k in lower), None)
    if not time_col or not rate_col:
        schema["status"] = "schema_unrecognized"
        schema["detected_time_column"] = time_col
        schema["detected_rate_column"] = rate_col
        return pd.DataFrame(), schema
    f["ts_ms"] = pd.to_numeric(f[time_col], errors="coerce")
    f["funding_rate"] = pd.to_numeric(f[rate_col], errors="coerce")
    f = f.dropna(subset=["ts_ms", "funding_rate"]).sort_values("ts_ms").drop_duplicates("ts_ms")
    f["ts_utc"] = pd.to_datetime(f["ts_ms"], unit="ms", utc=True)
    schema["status"] = "parsed"
    schema["detected_time_column"] = str(time_col)
    schema["detected_rate_column"] = str(rate_col)
    schema["rate_semantics"] = "realized_rate" if "realized" in str(rate_col).lower() else "funding_rate"
    schema["rows"] = int(len(f))
    schema["first_timestamp_utc"] = f["ts_utc"].min().isoformat() if len(f) else None
    schema["last_timestamp_utc"] = f["ts_utc"].max().isoformat() if len(f) else None
    return f, schema

def main():
    for p in (Q3_BOOK, LEDGER, SIGNALS):
        if not p.exists():
            raise FileNotFoundError(p)
    con = duckdb.connect()
    con.execute("SET memory_limit='5GB'")
    con.execute("SET threads=2")
    signal = pd.read_csv(SIGNALS)
    ledger = pd.read_parquet(LEDGER)
    signal["entry_sec"] = pd.to_numeric(signal["entry_sec"], errors="coerce").astype("Int64")
    ledger["entry_sec"] = pd.to_numeric(ledger["entry_sec"], errors="coerce").astype("Int64")
    ledger["exit_sec"] = pd.to_numeric(ledger["exit_sec"], errors="coerce").astype("Int64")
    signal["entry_ms"] = signal["entry_sec"].astype("int64") * 1000
    ledger["entry_ms"] = ledger["entry_sec"].astype("int64") * 1000
    ledger["exit_ms"] = ledger["exit_sec"].astype("int64") * 1000
    signal_cols = [c for c in ["candidate","split","entry_sec","m1_flow_imbalance_5m","m1_5m_return_bps","atr_bps","side_sign"] if c in signal.columns]
    trades = ledger.merge(signal[signal_cols].drop_duplicates(["candidate","split","entry_sec"]),
                          on=["candidate","split","entry_sec"], how="left", suffixes=("","_signal"))
    trades["net_after_spread_plus_2bps"] = pd.to_numeric(trades["gross_after_spread_bps"], errors="coerce") - EXTRA_COST_BPS
    print("TRADE_LEDGER_ROWS", len(trades), "SIGNAL_ROWS", len(signal), flush=True)

    book_cols = ["sec","mid","spread_bps","microprice","microprice_basis_bps",
        "bid_depth_1","ask_depth_1","bid_depth_5","ask_depth_5","bid_depth_10","ask_depth_10",
        "bid_depth_20","ask_depth_20","bid_depth_50","ask_depth_50",
        "bid_order_count_5","ask_order_count_5","bid_order_count_10","ask_order_count_10",
        "bid_order_count_20","ask_order_count_20","bid_order_count_50","ask_order_count_50",
        "bid_depth_1bps","ask_depth_1bps","bid_depth_2bps","ask_depth_2bps",
        "bid_depth_5bps","ask_depth_5bps","bid_depth_10bps","ask_depth_10bps",
        "book_imbalance_1","book_imbalance_5","book_imbalance_10","book_imbalance_20","book_imbalance_50",
        "book_imbalance_1bps","book_imbalance_2bps","book_imbalance_5bps","book_imbalance_10bps",
        "bid_depth_10_change_1s","ask_depth_10_change_1s","bid_depth_10_change_5s","ask_depth_10_change_5s",
        "bid_depth_10_change_30s","ask_depth_10_change_30s","bid_depth_10_change_60s","ask_depth_10_change_60s",
        "bid_depth_10_change_300s","ask_depth_10_change_300s",
        "book_imbalance_10_change_1s","book_imbalance_10_change_5s",
        "signed_flow","total_flow","trade_count","flow_imbalance","opposing_depth_5","pressure_ratio"]
    existing = set(con.execute(f"DESCRIBE SELECT * FROM read_parquet('{Q3_BOOK.as_posix()}')").fetchdf()["column_name"])
    selected_book_cols = [c for c in book_cols if c in existing]
    if "sec" not in selected_book_cols:
        raise ValueError("Expanded Q3 book parquet is missing sec")
    entry_sec_list = sorted(set(int(x) for x in signal["entry_sec"].dropna().astype("int64").tolist()))
    # Q3 sec buckets contain the latest book snapshot and all trades within that second.
    # Use entry_sec - 1 for explanatory/filter features so no post-decision same-second
    # trades or book updates can leak into the entry context.
    book_sec_list = sorted(set(x - 1 for x in entry_sec_list))
    in_sql = ",".join(str(x) for x in book_sec_list)
    book = con.execute(f"SELECT {','.join(selected_book_cols)} FROM read_parquet('{Q3_BOOK.as_posix()}') WHERE sec IN ({in_sql})").fetchdf()
    # The daily book archives overlap at a small number of second buckets. Do not
    # multiply signal/trade rows or arbitrarily select one conflicting snapshot:
    # leave those seconds without book context and record the exclusion.
    duplicate_book_secs = book.loc[book["sec"].duplicated(keep=False), "sec"].drop_duplicates()
    duplicate_book_seconds_dropped = int(len(duplicate_book_secs))
    if duplicate_book_seconds_dropped:
        book = book[~book["sec"].isin(duplicate_book_secs)].copy()
    book["book_feature_sec"] = book["sec"].astype("int64")
    book["book_feature_age_seconds"] = 1
    book["entry_sec"] = book["book_feature_sec"] + 1
    book = book.drop(columns=["sec"])
    signal_rows_before_book_join = len(signal)
    trade_rows_before_book_join = len(trades)
    signal = signal.merge(book, on="entry_sec", how="left", validate="many_to_one")
    trades = trades.merge(book, on="entry_sec", how="left", validate="many_to_one")
    if len(signal) != signal_rows_before_book_join or len(trades) != trade_rows_before_book_join:
        raise RuntimeError("Book context join changed signal/trade row counts")

    # Open interest and positioning: hourly partial series are joined with a conservative one-hour availability lag.
    oi_h = read_series("oi_hourly", FILES["oi_hourly"])
    oi_h = add_changes(oi_h, ["oi_contracts","oi_ccy","oi_usd"], [1,4,12,24])
    oi_d = read_series("oi_daily", FILES["oi_daily"])
    oi_d = add_changes(oi_d, ["oi_contracts","oi_ccy","oi_usd"], [1,3,7])
    trades = asof_attach(trades, oi_h, "oi_1h", 3600_000,
        ["oi_contracts","oi_ccy","oi_usd","oi_contracts_pct_change_1","oi_contracts_pct_change_4","oi_contracts_pct_change_12","oi_contracts_pct_change_24","oi_usd_pct_change_1","oi_usd_pct_change_4","oi_usd_pct_change_12","oi_usd_pct_change_24"])
    trades = asof_attach(trades, oi_d, "oi_1d", 86400_000,
        ["oi_contracts","oi_ccy","oi_usd","oi_contracts_pct_change_1","oi_contracts_pct_change_3","oi_contracts_pct_change_7","oi_usd_pct_change_1","oi_usd_pct_change_3","oi_usd_pct_change_7"])
    coverage = {"hourly_oi_rows": int(len(oi_h)), "hourly_oi_first": oi_h.ts_utc.min().isoformat(), "hourly_oi_last": oi_h.ts_utc.max().isoformat(),
                "daily_oi_rows": int(len(oi_d)), "daily_oi_first": oi_d.ts_utc.min().isoformat(), "daily_oi_last": oi_d.ts_utc.max().isoformat()}

    series_specs = [
        ("long_short_accounts_hourly","ls_accounts_1h",3600_000,["long_short_account_ratio"]),
        ("long_short_accounts_daily","ls_accounts_1d",86400_000,["long_short_account_ratio"]),
        ("top_trader_accounts_hourly","top_accounts_1h",3600_000,["top_trader_long_short_account_ratio"]),
        ("top_trader_accounts_daily","top_accounts_1d",86400_000,["top_trader_long_short_account_ratio"]),
        ("top_trader_positions_hourly","top_positions_1h",3600_000,["top_trader_long_short_position_ratio"]),
        ("top_trader_positions_daily","top_positions_1d",86400_000,["top_trader_long_short_position_ratio"]),
        ("taker_contract_hourly","taker_contract_1h",3600_000,["buy_volume","sell_volume"]),
        ("taker_contract_daily","taker_contract_1d",86400_000,["buy_volume","sell_volume"]),
        ("contracts_oi_volume_daily","contracts_oi_volume_1d",86400_000,["oi_usd","volume_usd"]),
        ("taker_volume_btc_daily","taker_btc_1d",86400_000,["buy_volume","sell_volume"]),
    ]
    for key, prefix, lag, cols in series_specs:
        d = read_series(key, FILES[key])
        if len(d):
            if "buy_volume" in d.columns and "sell_volume" in d.columns:
                d["taker_buy_sell_ratio"] = d["buy_volume"] / d["sell_volume"].replace(0,np.nan)
                d["taker_signed_volume"] = d["buy_volume"] - d["sell_volume"]
            trades = asof_attach(trades, d, prefix, lag, cols + [c for c in ["taker_buy_sell_ratio","taker_signed_volume"] if c in d.columns])
            coverage[key] = {"rows":int(len(d)), "first":d.ts_utc.min().isoformat(), "last":d.ts_utc.max().isoformat()}
        else:
            coverage[key] = {"rows":0}

    # Mark/index premium uses only a fully closed one-minute candle.
    mark = read_series("mark_price_1m", FILES["mark_price_1m"])
    index = read_series("index_price_1m", FILES["index_price_1m"])
    if "close" in mark.columns and "close" in index.columns:
        mark = mark[["ts_ms","close"]].rename(columns={"close":"mark_close"})
        index = index[["ts_ms","close"]].rename(columns={"close":"index_close"})
        premium = mark.merge(index,on="ts_ms",how="inner")
        premium["mark_index_premium_bps"] = (premium.mark_close/premium.index_close-1)*10000
        premium["mark_index_price_diff"] = premium.mark_close-premium.index_close
        trades = asof_attach(trades,premium,"mark_index",60_000,
            ["mark_close","index_close","mark_index_premium_bps","mark_index_price_diff"])
        coverage["mark_price_1m"]={"rows":int(len(mark))}
        coverage["index_price_1m"]={"rows":int(len(index))}
    else:
        coverage["mark_index_status"]="close_field_missing"

    funding, funding_schema = read_funding()
    (ROOT/"funding_archive_schema.json").write_text(json.dumps(funding_schema,indent=2))
    if not funding.empty:
        funding_for_join = funding[["ts_ms","funding_rate"]].copy()
        trades = asof_attach(trades,funding_for_join,"funding",0,["funding_rate"])
        rates = funding.ts_ms.to_numpy(dtype=np.int64)
        vals = funding.funding_rate.to_numpy(dtype=float)
        cashflows=[]
        for row in trades.itertuples(index=False):
            lo=np.searchsorted(rates,int(row.entry_ms),side="right")
            hi=np.searchsorted(rates,int(row.exit_ms),side="right")
            signed=float(np.sum(vals[lo:hi])) if hi>lo else 0.0
            side=1 if str(row.side).lower()=="long" else -1
            cashflows.append(-side*signed*10000.0)
        trades["funding_cashflow_bps_estimate"] = cashflows
        trades["net_after_spread_cost_and_funding_estimate"] = trades["net_after_spread_plus_2bps"] + trades["funding_cashflow_bps_estimate"]
    else:
        trades["funding_cashflow_bps_estimate"] = np.nan
        trades["net_after_spread_cost_and_funding_estimate"] = np.nan

    # Keep every candidate and configuration in the enriched ledger; focused tables are exploratory.
    trades.to_csv(ROOT/"context_enriched_trade_ledger.csv",index=False)
    signal.to_csv(ROOT/"context_enriched_signal_events.csv",index=False)

    selected = trades[
        (trades["candidate"]=="CAND_A_downtrend_midvol_long_mom6_q1") &
        (trades["entry_filter"].isin(["none","m1_5m_flow_agrees","m1_5m_return_agrees",
            "m1_last_minute_flow_agrees","m1_last_minute_return_agrees",
            "m1_path_consistency_ge_0_6","m1_path_consistency_ge_0_8"])) &
        (trades["exit_model"]=="time") &
        (pd.to_numeric(trades["max_hold_minutes"],errors="coerce").isin([30,60]))
    ].copy()
    summary_rows=[]
    for keys,g in selected.groupby(["split","entry_filter","max_hold_minutes"],dropna=False):
        ret=pd.to_numeric(g["net_after_spread_plus_2bps"],errors="coerce").dropna()
        wins=ret[ret>0]; losses=ret[ret<0]
        gp=float(wins.sum()); gl=float(-losses.sum())
        summary_rows.append({"split":keys[0],"entry_filter":keys[1],"max_hold_minutes":int(keys[2]),
            "trades":int(len(ret)),"mean_net_bps_after_spread_plus_2bps":float(ret.mean()) if len(ret) else None,
            "median_net_bps":float(ret.median()) if len(ret) else None,"win_rate":float((ret>0).mean()) if len(ret) else None,
            "profit_factor":gp/gl if gl>0 else None,
            "mean_net_bps_with_funding_estimate":float(pd.to_numeric(g["net_after_spread_cost_and_funding_estimate"],errors="coerce").mean()) if g["net_after_spread_cost_and_funding_estimate"].notna().any() else None})
    pd.DataFrame(summary_rows).to_csv(ROOT/"candidate_a_context_ablation.csv",index=False)

    # Correlations use only the unfiltered Candidate A baseline so that the same
    # signal is not repeated across overlapping entry filters.
    correlation_selected = selected[selected["entry_filter"] == "none"].copy()
    metric_cols=[c for c in trades.columns if any(k in c for k in [
        "spread_bps","book_imbalance","bid_depth","ask_depth","microprice_basis","pressure_ratio",
        "oi_1h_","oi_1d_","ls_accounts","top_accounts","top_positions","funding_rate",
        "mark_index_premium","taker_contract","taker_btc"
    ])]
    correlations=[]
    # Keep each signal once per fixed exit horizon and chronological segment.
    for (split_name, hold_minutes), corr_group in correlation_selected.groupby(["split","max_hold_minutes"],dropna=False):
        for metric in metric_cols:
            x=pd.to_numeric(corr_group[metric],errors="coerce") if metric in corr_group.columns else pd.Series(dtype=float)
            y=pd.to_numeric(corr_group["net_after_spread_plus_2bps"],errors="coerce")
            z=pd.DataFrame({"x":x,"y":y}).replace([np.inf,-np.inf],np.nan).dropna()
            if len(z)>=8 and z.x.nunique()>1:
                correlations.append({"split":str(split_name),"max_hold_minutes":int(hold_minutes),
                    "metric":metric,"n":int(len(z)),"spearman":float(z.x.corr(z.y,method="spearman")),
                    "pearson":float(z.x.corr(z.y))})
    corr_df = pd.DataFrame(correlations)
    if not corr_df.empty:
        corr_df = corr_df.sort_values("spearman",key=lambda s:s.abs(),ascending=False)
    corr_df.to_csv(ROOT/"candidate_a_context_correlations.csv",index=False)

    metadata={
        "experiment":"EXP-0007",
        "instrument":"OKX BTC-USDT-SWAP",
        "source_window":"October 2026 UTC",
        "candidate_trade_rows":int(len(trades)),
        "candidate_signal_rows":int(len(signal)),
        "candidate_a_selected_rows":int(len(selected)),
        "extra_roundtrip_cost_bps":EXTRA_COST_BPS,
        "book_feature_availability_lag_seconds":1,
        "duplicate_book_seconds_dropped":duplicate_book_seconds_dropped,
        "book_feature_join_policy":"Use the fully completed second immediately before entry_sec (book_feature_sec = entry_sec - 1) for all explanatory/filter book and trade-flow features.",
        "book_feature_columns_available":selected_book_cols,
        "source_coverage":coverage,
        "funding_archive":funding_schema,
        "hourly_join_policy":"As-of join using only observations timestamped at least one hour before entry.",
        "daily_join_policy":"As-of join using only observations timestamped at least 24 hours before entry.",
        "mark_index_join_policy":"Use only a fully closed 1-minute candle; join with a one-minute availability lag.",
        "funding_cashflow_policy":"Sum funding rate records whose timestamps fall strictly after entry and at or before exit; long pays positive rates, short receives. This remains an estimate until archive field semantics are verified.",
        "limitations":[
            "October 21-31 was previously inspected and is not a pristine holdout.",
            "Hourly OI and positioning are partial and start around October 13.",
            "Daily positioning is slow context and cannot be used as a 5-minute trigger.",
            "No dedicated historical liquidation feed exists in the current dataset inventory; liquidation-like states cannot be called confirmed liquidations.",
            "Order-book metrics are displayed liquidity snapshots, not guaranteed fills; 400/5000-level archives are not yet included in this first enrichment pass.",
            "Funding cashflow is provisional until the archive schema and timestamp semantics are confirmed.",
            "Candidate A trade sample is small; feature correlations are exploratory and do not establish causality.",
            "No untouched out-of-sample period exists in this October sample."
        ]
    }
    (ROOT/"context_coverage_and_metadata.json").write_text(json.dumps(metadata,indent=2))
    print("EXP0007_COMPLETE",json.dumps(metadata,indent=2),flush=True)
    print("CANDIDATE_A_CONTEXT_ABLATION\n",pd.DataFrame(summary_rows).to_string(index=False),flush=True)
    print("EXP0007_OUTPUTS",str(ROOT),flush=True)

if __name__=="__main__":
    main()
