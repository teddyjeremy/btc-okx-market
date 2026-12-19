#!/usr/bin/env python3
"""EXP-0052: causal large-print concentration versus fragmented source-0 flow."""
from pathlib import Path
import json, os, shutil, tempfile, zipfile
import numpy as np
import pandas as pd
import duckdb
from huggingface_hub import hf_hub_download

START_MS=1790812800000
END_MS=1793491200000
ARCHIVE="raw/okx/trades/2026/10/BTC-USDT-SWAP-trades-2026-10.zip"
OUT=Path("research-output/exp0052-large-print-concentration")
BOOT=8000
SEED=52052
HORIZONS=(1,3,6,12)  # completed 5m bars = 5/15/30/60 minutes
TICK_MS=300000

def one(root, pattern):
    found=list(Path(root).rglob(pattern))
    if len(found)!=1: raise RuntimeError(f"Expected one {pattern} under {root}; found {len(found)}")
    return found[0]

def day_ci(frame, value, seed):
    x=frame.dropna(subset=[value]).copy()
    groups={d:g[value].to_numpy(float) for d,g in x.groupby("date")}
    days=np.array(sorted(groups))
    if len(days)<2 or not len(x): return (float(x[value].mean()) if len(x) else np.nan,np.nan,np.nan,len(days),np.nan)
    rng=np.random.default_rng(seed); draws=np.empty(BOOT)
    for k in range(BOOT):
        chosen=rng.choice(days,size=len(days),replace=True)
        vals=np.concatenate([groups[d] for d in chosen])
        draws[k]=vals.mean()
    lo,hi=np.quantile(draws,[.025,.975])
    p=min(1.0,2*min(float(np.mean(draws<=0)),float(np.mean(draws>=0))))
    return float(x[value].mean()),float(lo),float(hi),len(days),p

def bh_adjust(pvals):
    p=np.asarray(pvals,dtype=float); n=len(p)
    order=np.argsort(p); q=np.empty(n); running=1.0
    for rank in range(n-1,-1,-1):
        idx=order[rank]; running=min(running,p[idx]*n/(rank+1)); q[idx]=running
    return q

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    q3=one("q3-source","q3_joined.parquet")
    cache=Path(tempfile.mkdtemp(prefix="exp0052-hf-"))
    try:
        archive=hf_hub_download(repo_id="ndeda/btc-okx-market-data",repo_type="dataset",
            filename=ARCHIVE,cache_dir=str(cache),token=os.getenv("HF_TOKEN") or None)
        csv=OUT/"raw_source0.csv"
        with zipfile.ZipFile(archive) as z:
            members=[n for n in z.namelist() if n.lower().endswith(".csv")]
            if len(members)!=1: raise RuntimeError(f"Expected one raw trade CSV, got {members}")
            with z.open(members[0]) as src,csv.open("wb") as dst:
                shutil.copyfileobj(src,dst,8*1024*1024)
        db=duckdb.connect()
        db.execute("SET memory_limit='6GB'"); db.execute("SET threads=2")
        cp=str(csv.resolve()).replace("'","''")
        qpath=str(q3.resolve()).replace("'","''")
        schema="""read_csv('{path}',header=true,auto_detect=false,
          columns={{'instrument_name':'VARCHAR','trade_id':'VARCHAR','side':'VARCHAR',
          'price':'DOUBLE','size':'DOUBLE','created_time':'BIGINT','source':'VARCHAR'}},
          delim=',',quote='"',escape='"',nullstr='',ignore_errors=false)"""
        raw=schema.format(path=cp)
        # Prior-UTC-day q95 thresholds use all available source-0 context, including Sep 30.
        daily=db.execute(f"""SELECT strftime(epoch_ms(created_time),'%Y-%m-%d') AS trade_day,
            approx_quantile(size,0.95)::DOUBLE q95
          FROM {raw} WHERE instrument_name='BTC-USDT-SWAP' AND trim(source)='0'
            AND size>0 AND created_time<{END_MS}
          GROUP BY 1 ORDER BY 1""").fetchdf()
        daily["trade_day"]=pd.to_datetime(daily.trade_day,utc=True)
        daily["q95_previous_day"]=daily.q95.shift(1)
        daily["day_key"]=daily.trade_day.dt.strftime("%Y-%m-%d")
        threshold=OUT/"daily_thresholds.parquet"
        daily[["day_key","q95_previous_day"]].to_parquet(threshold,index=False)
        tp=str(threshold.resolve()).replace("'","''")
        # Rank individual prints within each 5m interval for top-five share.
        trade_sql=f"""WITH base AS (
          SELECT CAST(FLOOR(created_time/{TICK_MS}.0) AS BIGINT)*{TICK_MS} bucket_ms,
            strftime(epoch_ms(created_time),'%Y-%m-%d') AS trade_day,
            lower(side) side, size::DOUBLE size, CAST(created_time AS BIGINT) ts
          FROM {raw}
          WHERE instrument_name='BTC-USDT-SWAP' AND trim(source)='0'
            AND created_time>={START_MS} AND created_time<{END_MS}
            AND price>0 AND size>0
        ), ranked AS (
          SELECT b.*,t.q95_previous_day,
            row_number() OVER(PARTITION BY bucket_ms ORDER BY size DESC,ts) rn
          FROM base b LEFT JOIN read_parquet('{tp}') t ON b.trade_day=t.day_key
        )
        SELECT bucket_ms,trade_day,COUNT(*)::BIGINT trade_count,
          SUM(size)::DOUBLE total_qty,
          SUM(size) FILTER(WHERE side='buy')::DOUBLE buy_qty,
          SUM(size) FILTER(WHERE side='sell')::DOUBLE sell_qty,
          SUM(size) FILTER(WHERE size>=q95_previous_day)::DOUBLE large_qty,
          SUM(size) FILTER(WHERE rn<=5)::DOUBLE top5_qty,
          MAX(size)::DOUBLE max_size,
          MAX(q95_previous_day)::DOUBLE prior_day_q95,
          SUM(size*size)::DOUBLE sum_sq
        FROM ranked GROUP BY bucket_ms,trade_day ORDER BY bucket_ms"""
        trades=db.execute(trade_sql).fetchdf()
        # One-second panel -> completed 5m bars. Volatility is realised within each bar.
        book_sql=f"""WITH x AS (
          SELECT CAST(sec AS BIGINT) sec,mid::DOUBLE mid,spread_bps::DOUBLE spread,
            bid_depth_10::DOUBLE bid10,ask_depth_10::DOUBLE ask10,
            lag(mid) OVER(ORDER BY sec)::DOUBLE prev_mid
          FROM read_parquet('{qpath}') WHERE mid>0
        )
        SELECT CAST(FLOOR(sec/300.0) AS BIGINT)*300 bucket_sec,
          COUNT(*)::BIGINT book_n,MIN(sec) first_sec,MAX(sec) last_sec,
          FIRST(mid ORDER BY sec)::DOUBLE open_mid,LAST(mid ORDER BY sec)::DOUBLE close_mid,
          MAX(mid)::DOUBLE high_mid,MIN(mid)::DOUBLE low_mid,
          AVG(spread)::DOUBLE spread,AVG(bid10)::DOUBLE bid10,AVG(ask10)::DOUBLE ask10,
          SQRT(SUM(POWER(LN(mid/prev_mid),2))) * 10000 AS rv5
        FROM x WHERE prev_mid>0 GROUP BY bucket_sec ORDER BY bucket_sec"""
        book=db.execute(book_sql).fetchdf()
        db.close()
        csv.unlink(missing_ok=True)
        shutil.rmtree(cache,ignore_errors=True)
        # Q3 timestamps are seconds; raw trade buckets are milliseconds.
        # Normalize explicitly before joining so a unit mismatch cannot silently
        # turn every trade bar into a zero-volume bar.
        trades["bucket_sec"]=(trades["bucket_ms"]//1000).astype("int64")
        d=book.merge(trades,on="bucket_sec",how="left",validate="one_to_one")
        matched_trade_bars=int(d["trade_count"].notna().sum())
        if matched_trade_bars==0:
            raise RuntimeError("No trade bars joined to Q3 panel after timestamp normalization; inspect units/coverage")
        d=d.sort_values("bucket_sec").reset_index(drop=True)
        d["dt"]=pd.to_datetime(d.bucket_sec+300,unit="s",utc=True)
        d["date"]=d.dt.dt.strftime("%Y-%m-%d")
        d["valid_book"]=(d.book_n>=240)&((d.last_sec-d.first_sec)>=239)
        for c in ["trade_count","total_qty","buy_qty","sell_qty","large_qty","top5_qty","max_size","sum_sq"]:
            d[c]=d[c].fillna(0.0)
        d["imbalance"]=(d.buy_qty-d.sell_qty)/d.total_qty.replace(0,np.nan)
        d["large_share"]=d.large_qty/d.total_qty.replace(0,np.nan)
        d["top5_share"]=d.top5_qty/d.total_qty.replace(0,np.nan)
        d["max_share"]=d.max_size/d.total_qty.replace(0,np.nan)
        d["hhi"]=d.sum_sq/d.total_qty.pow(2).replace(0,np.nan)
        d["depth10"]=(d.bid10+d.ask10)/2
        d["bar_ret_bps"]=np.log(d.close_mid/d.open_mid)*10000
        d["prior_ret_bps"]=np.log(d.close_mid.shift(1)/d.close_mid.shift(2))*10000
        d["prior_rv5"]=d.rv5.shift(1)
        d["prior_spread"]=d.spread.shift(1)
        d["prior_depth10"]=d.depth10.shift(1)
        d["log_qty"]=np.log(d.total_qty.replace(0,np.nan))
        d["abs_imbalance"]=d.imbalance.abs()
        # Strictly trailing 7-day cutoffs; closed='left' excludes the current 5m bar.
        idx=pd.DatetimeIndex(d.dt)
        series=pd.Series(d.large_share.to_numpy(),index=idx)
        d["large_q80"]=series.rolling("7D",closed="left",min_periods=288).quantile(.80).to_numpy()
        d["large_q20"]=series.rolling("7D",closed="left",min_periods=288).quantile(.20).to_numpy()
        d["vol_q"]=d.groupby("date").prior_rv5.transform(
            lambda x:pd.qcut(x.rank(method="first"),5,labels=False,duplicates="drop"))
        base=d.valid_book & d.prior_day_q95.notna() & d.large_share.notna() & d.large_q80.notna() & d.vol_q.notna() & d.imbalance.abs().ge(.20) & d.prior_rv5.notna() & d.prior_ret_bps.notna() & d.prior_spread.notna() & d.prior_depth10.notna()
        d["direction"]=np.where(d.imbalance>0,"long","short")
        d["concentration_group"]=np.select(
            [base & d.large_share.ge(d.large_q80),base & d.large_share.le(d.large_q20)],
            ["large_concentrated","fragmented"],default="")
        # De-overlap each class and direction by 60m.
        events=[]
        for (group,direction),g in d[d.concentration_group.ne("")].groupby(["concentration_group","direction"]):
            last=-10**18
            for row in g.sort_values("bucket_sec").itertuples():
                ts=int(row.bucket_sec)
                if ts-last<3600: continue
                i=int(row.Index); last=ts
                vals={}
                for n,h in zip(("5m","15m","30m","60m"),HORIZONS):
                    j=i+h
                    if j>=len(d): vals[f"ret_{n}_bps"]=np.nan; vals[f"net_{n}_bps"]=np.nan
                    else:
                        ret=np.log(float(d.close_mid.iloc[j])/float(row.close_mid))*10000*(1 if direction=="long" else -1)
                        vals[f"ret_{n}_bps"]=ret
                        vals[f"net_{n}_bps"]=ret-(float(row.spread)+float(d.spread.iloc[j]))/2-4
                if not np.isfinite(vals["ret_60m_bps"]): continue
                events.append(dict(event_id=f"{group}_{direction}_{ts}",bucket_sec=ts,
                    date=row.date,tod=int(pd.Timestamp(row.dt).hour*60+pd.Timestamp(row.dt).minute),
                    group=group,direction=direction,trade_count=int(row.trade_count),
                    total_qty=float(row.total_qty),imbalance=float(row.imbalance),
                    large_share=float(row.large_share),top5_share=float(row.top5_share),
                    max_share=float(row.max_share),hhi=float(row.hhi),vol_q=int(row.vol_q),
                    prior_rv5=float(row.prior_rv5),prior_ret_bps=float(row.prior_ret_bps),
                    prior_spread=float(row.prior_spread),prior_depth10=float(row.prior_depth10),
                    spread=float(row.spread),
                    mfe_60m_bps=(float((np.max(d.high_mid.iloc[i+1:i+13])/float(row.close_mid)-1)*10000) if direction=="long" else float((float(row.close_mid)-np.min(d.low_mid.iloc[i+1:i+13]))/float(row.close_mid)*10000)),
                    mae_60m_bps=(float((np.min(d.low_mid.iloc[i+1:i+13])/float(row.close_mid)-1)*10000) if direction=="long" else float((float(row.close_mid)-np.max(d.high_mid.iloc[i+1:i+13]))/float(row.close_mid)*10000)),**vals))
        ev=pd.DataFrame(events)
        if ev.empty: raise RuntimeError("No large-concentration/fragmented events; inspect coverage and thresholds")
        # Match each high-concentration event to up to two fragmented-flow events.
        feature_cols=["log_qty","abs_imbalance","prior_rv5","prior_ret_bps","prior_spread","prior_depth10"]
        d["log_qty"]=np.log(d.total_qty.replace(0,np.nan))
        ev["log_qty"]=np.log(ev.total_qty)
        ev["abs_imbalance"]=ev.imbalance.abs()
        high=ev[ev.group.eq("large_concentrated")].copy()
        low=ev[ev.group.eq("fragmented")].copy()
        # Exclude fragmented controls whose 60m outcome windows overlap high-event windows.
        high_times=high.bucket_sec.to_numpy(dtype=np.int64)
        if len(high_times):
            low=low.loc[~low.bucket_sec.map(lambda t: bool(np.any(np.abs(high_times-int(t))<3600)))].copy()
        matches=[]; used=set()
        for e in high.itertuples():
            pool=low[(low.date==e.date)&(low.direction==e.direction)&(low.vol_q==e.vol_q)].copy()
            delta=(pool.bucket_sec.astype("int64")-int(e.bucket_sec)).abs()
            pool=pool[(delta>=3600)&(delta<=10800)&(~pool.bucket_sec.isin(used))]
            if pool.empty: continue
            arr=pool[feature_cols].to_numpy(float)
            target=np.array([getattr(e,c) for c in feature_cols],dtype=float)
            med=np.nanmedian(arr,axis=0); mad=np.nanmedian(np.abs(arr-med),axis=0)*1.4826
            mad=np.where(np.isfinite(mad)&(mad>1e-9),mad,1.0)
            dist=np.sqrt(np.nanmean(((arr-target)/mad)**2,axis=1))
            pool=pool.assign(match_distance=dist).sort_values("match_distance")
            selected=[]
            for r in pool.itertuples():
                t=int(r.bucket_sec)
                if any(abs(t-x)<3600 for x in used|set(selected)): continue
                selected.append(t); used.add(t)
                matches.append(dict(event_id=e.event_id,control_id=r.event_id,
                    event_sec=int(e.bucket_sec),control_sec=t,date=e.date,direction=e.direction,
                    match_distance=float(r.match_distance),control_group=r.group))
                if len(selected)==2: break
        m=pd.DataFrame(matches)
        # Paired event-level differences: average the selected fragmented controls per event.
        metric_rows=[]
        if len(m):
            for direction in ("long","short"):
                for horizon in ("5m","15m","30m","60m"):
                    retcol=f"ret_{horizon}_bps"
                    netcol=f"net_{horizon}_bps"
                    hi=high[high.direction.eq(direction)].copy()
                    lo=low[low.direction.eq(direction)].copy()
                    hi["date"]=hi.date.astype(str); lo["date"]=lo.date.astype(str)
                    ctrl=lo.set_index("event_id")
                    pairs=[]
                    for e in hi.itertuples():
                        mm=m[m.event_id.eq(e.event_id)]
                        vals=[float(ctrl.loc[x,retcol]) for x in mm.control_id if x in ctrl.index]
                        nvals=[float(ctrl.loc[x,netcol]) for x in mm.control_id if x in ctrl.index]
                        if vals:
                            pairs.append(dict(event_id=e.event_id,date=e.date,
                                event_return=float(getattr(e,retcol)),control_return=float(np.mean(vals)),
                                diff=float(getattr(e,retcol)-np.mean(vals)),
                                event_net=float(getattr(e,netcol)),control_net=float(np.mean(nvals))))
                    pf=pd.DataFrame(pairs)
                    if len(pf):
                        mean,lo_ci,hi_ci,days,pval=day_ci(pf,"diff",SEED+len(metric_rows))
                        em,elo,ehi,edays,epval=day_ci(pf,"event_net",SEED+100+len(metric_rows))
                        metric_rows.append(dict(direction=direction,horizon=horizon,n_pairs=len(pf),
                            active_dates=days,event_mean_bps=float(pf.event_return.mean()),
                            control_mean_bps=float(pf.control_return.mean()),paired_diff_bps=mean,
                            paired_ci_low=lo_ci,paired_ci_high=hi_ci,paired_bootstrap_p=pval,event_net_mean_bps=float(pf.event_net.mean()),
                            event_net_ci_low=elo,event_net_ci_high=ehi,event_net_bootstrap_p=epval,median_event_bps=float(pf.event_return.median()),
                            median_control_bps=float(pf.control_return.median()),median_diff_bps=float(pf["diff"].median())))
        summary=pd.DataFrame(metric_rows)
        if len(summary):
            summary["bh_q"]=bh_adjust(summary.paired_bootstrap_p.fillna(1).to_numpy())
        ev.to_csv(OUT/"event_ledger.csv",index=False)
        m.to_csv(OUT/"matched_pairs.csv",index=False)
        summary.to_csv(OUT/"matched_summary.csv",index=False)
        daily.to_csv(OUT/"daily_large_print_thresholds.csv",index=False)
        meta=dict(experiment="EXP-0052",book_5m_bars=int(len(book)),trade_5m_bars=int(len(trades)),
            matched_trade_5m_bars=matched_trade_bars,
            event_rows=int(len(ev)),high_events=int(len(high)),fragmented_events=int(len(low)),
            matched_events=int(m.event_id.nunique()) if len(m) else 0,matched_controls=int(len(m)),
            matched_event_coverage=float(m.event_id.nunique()/len(high)) if len(m) and len(high) else 0,
            trade_source="source 0 normal public trades only; source 1/RPI excluded",
            large_threshold="prior UTC day's source-0 individual trade-size q95",
            concentration_cutoffs="strictly trailing 7d q80/q20, closed-left, >=288 prior bars",
            deoverlap="one event per concentration class and direction per 60 minutes",
            matching="same date, direction, date-specific prior-volatility quintile; 60-180m separation; nearest up to two on log total quantity, absolute imbalance, prior RV, prior return, spread and top10 depth; controls used once",
            costs="net diagnostic subtracts half-spread at entry and exit plus 1bp/side fee and 1bp/side slippage; not fill simulation",
            limitations=["Large prints do not identify institutions or intent.","Q3 book panel is aggregate; no order identity or queue.","No OI or positioning join.","One-second midpoint and spread-based cost estimates are not actual fills.","No November data used."])
        (OUT/"summary.json").write_text(json.dumps(meta,indent=2))
        print(json.dumps(meta,indent=2)); print(summary.to_string(index=False))
    finally:
        shutil.rmtree(cache,ignore_errors=True)

if __name__=="__main__": main()
