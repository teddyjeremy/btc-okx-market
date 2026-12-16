#!/usr/bin/env python3
"""EXP-0036 exact OKX funding cashflow audit on corrected EXP-0035 trades."""
from pathlib import Path
import io, json, os, zipfile
import numpy as np
import pandas as pd
from huggingface_hub import hf_hub_download

IN=Path("input")
OUT=Path("research-output/exp0036-funding-cashflow-audit")
FUNDING_PATH="raw/okx/funding/2026/10/BTC-USDT-SWAP-fundingrates-2026-10.zip"

def funding_series():
    path=hf_hub_download(repo_id="ndeda/btc-okx-market-data",repo_type="dataset",
        filename=FUNDING_PATH,cache_dir="hf-cache",token=os.getenv("HF_TOKEN") or None)
    frames=[]; audit={"archive":FUNDING_PATH,"members":[]}
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if name.endswith("/"): continue
            try:
                d=pd.read_csv(io.BytesIO(z.read(name)))
                audit["members"].append({"name":name,"rows":len(d),"columns":list(d.columns)})
                frames.append(d)
            except Exception as e:
                audit["members"].append({"name":name,"error":str(e)})
    if not frames: raise RuntimeError("No readable funding CSV members")
    d=pd.concat(frames,ignore_index=True)
    lower={str(c).lower():c for c in d.columns}
    tc=next((lower[k] for k in ("fundingtime","funding_time","ts","timestamp","time") if k in lower),None)
    rc=next((lower[k] for k in ("realizedrate","fundingrate","funding_rate","rate") if k in lower),None)
    if tc is None or rc is None: raise RuntimeError(f"Unrecognized funding schema: {list(d.columns)}")
    d["funding_ts_ms"]=pd.to_numeric(d[tc],errors="coerce")
    d["rate"]=pd.to_numeric(d[rc],errors="coerce")
    d=d.dropna(subset=["funding_ts_ms","rate"]).sort_values("funding_ts_ms").drop_duplicates("funding_ts_ms")
    d["funding_ts_ms"]=d.funding_ts_ms.astype("int64")
    audit.update({"status":"parsed","time_column":tc,"rate_column":rc,
      "rate_semantics":"realizedRate" if "realized" in rc.lower() else "fundingRate",
      "rows":len(d),"first_funding_utc":pd.to_datetime(d.funding_ts_ms.min(),unit="ms",utc=True).isoformat(),
      "last_funding_utc":pd.to_datetime(d.funding_ts_ms.max(),unit="ms",utc=True).isoformat()})
    return d[["funding_ts_ms","rate"]],audit

def boot_ci(a,seed,n=5000):
    a=np.asarray(a,float);a=a[np.isfinite(a)]
    if len(a)<8:return [None,None],None
    rng=np.random.default_rng(seed);b=np.empty(n)
    for i in range(n): b[i]=rng.choice(a,size=len(a),replace=True).mean()
    lo,hi=np.quantile(b,[.025,.975])
    obs=a.mean();center=a-obs
    null=np.empty(n)
    for i in range(n): null[i]=rng.choice(center,size=len(center),replace=True).mean()
    p=(np.sum(np.abs(null)>=abs(obs))+1)/(n+1)
    return [float(lo),float(hi)],float(p)

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    trades=pd.read_csv(IN/"trade_ledger.csv")
    required={"entry_sec","exit_sec","trade_side","gross_bps","split","reference","event","label_direction","side_alignment","entry_timing","exit_style"}
    if not required.issubset(trades.columns): raise RuntimeError(f"Ledger missing {required-set(trades.columns)}")
    funding,audit=funding_series()
    if len(funding)<80: raise RuntimeError(f"Funding coverage unexpectedly low: {len(funding)}")
    # Funding is paid at the exchange settlement timestamp. Include settlements
    # strictly after entry and at/before exit, matching the position's exposure.
    times=funding.funding_ts_ms.to_numpy(np.int64)
    rates=funding.rate.to_numpy(float)
    payments=[];counts=[];details=[]
    side=np.where(trades.trade_side.eq("long"),1.0,-1.0)
    for i,r in enumerate(trades.itertuples(index=False)):
        lo=int(r.entry_sec)*1000; hi=int(r.exit_sec)*1000
        a=np.searchsorted(times,lo,side="right");b=np.searchsorted(times,hi,side="right")
        idx=np.arange(a,b)
        cash=-side[i]*rates[idx]*10000.0
        payments.append(float(cash.sum()) if len(idx) else 0.0)
        counts.append(int(len(idx)))
        details.append(";".join(f"{int(times[k])}:{rates[k]:.12g}:{cash[j]:.6f}" for j,k in enumerate(idx)))
    trades["funding_cashflow_bps"]=payments
    trades["funding_settlements_crossed"]=counts
    trades["funding_settlement_detail"]=details
    trades.to_csv(OUT/"trade_ledger_with_funding.csv",index=False)
    summary=[]
    keys=["reference","event","label_direction","trade_side","side_alignment","entry_timing","exit_style","split"]
    for key,g in trades.groupby(keys,dropna=False):
        for fee in (0,1,2):
            for slip in (0,1,2):
                net=g.gross_bps - 2*fee - slip + g.funding_cashflow_bps
                dates=pd.to_datetime(g.event_ms-300000,unit="ms",utc=True).dt.strftime("%Y-%m-%d")
                daily=pd.DataFrame({"date":dates,"net":net}).groupby("date").net.mean()
                ci,p=boot_ci(daily.to_numpy(),90000+len(summary))
                wins=net[net>0];loss=net[net<0]
                summary.append({**dict(zip(keys,key)),"trades":int(len(g)),"active_dates":int(dates.nunique()),
                  "fee_per_side_bps":fee,"extra_roundtrip_slippage_bps":slip,
                  "mean_gross_quote_bps":float(g.gross_bps.mean()),
                  "mean_funding_cashflow_bps":float(g.funding_cashflow_bps.mean()),
                  "trades_crossing_funding_pct":float((g.funding_settlements_crossed>0).mean()*100),
                  "mean_net_after_funding_bps":float(net.mean()),"median_net_after_funding_bps":float(net.median()),
                  "win_rate_after_funding_pct":float((net>0).mean()*100),
                  "profit_factor_after_funding":float(wins.sum()/abs(loss.sum())) if len(loss) else None,
                  "p10_net_after_funding_bps":float(net.quantile(.1)),
                  "daily_ci95":ci,"daily_bootstrap_p":p})
    pd.DataFrame(summary).to_csv(OUT/"funding_adjusted_summary.csv",index=False)
    # Independent settlement audit and payment sign checks.
    audit["trade_rows"]=int(len(trades))
    audit["trades_crossing_at_least_one_settlement"]=int((trades.funding_settlements_crossed>0).sum())
    audit["total_trade_settlement_exposures"]=int(trades.funding_settlements_crossed.sum())
    audit["positive_rate_long_payment_sign_check"]=float((-1.0*0.001*10000))
    audit["cashflow_formula"]="long: -rate*10000 bps; short: +rate*10000 bps; only settlements entry < funding timestamp <= exit"
    audit["rate_unit_check"]="Funding rate must be decimal fraction; values outside [-0.01,+0.01] trigger failure."
    if (funding.rate.abs()>0.01).any(): raise RuntimeError("Funding rate magnitude >1%; possible percent-vs-decimal unit mismatch")
    audit["mean_rate"]=float(funding.rate.mean())
    audit["coverage_note"]="Use actual funding archive timestamps, not as-of-forward-filled panel values."
    audit["limitations"]=["Funding cashflow uses notional-normalized bps; assumes constant notional and no position size changes.",
      "No funding payment for positions not open at settlement timestamp.",
      "Fees/slippage are sensitivity assumptions from EXP-0035; spread crossing is already represented by bid/ask entry/exit prices.",
      "Trade configurations overlap and are not independent samples.",
      "Funding settlement calculations do not establish participant identity or intent."]
    (OUT/"metadata.json").write_text(json.dumps(audit,indent=2))
    print(json.dumps({"funding_rows":len(funding),"trade_rows":len(trades),
      "trades_crossing_funding":audit["trades_crossing_at_least_one_settlement"],
      "total_settlement_exposures":audit["total_trade_settlement_exposures"],
      "summary_rows":len(summary)},indent=2),flush=True)

if __name__=="__main__": main()
