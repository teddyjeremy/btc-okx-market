from __future__ import annotations
"""EXP-0043: causal October 5m opportunity catalogue from Q3 one-second panel.

Signals are formed only after a complete 5m bar. Entry reference is the first
available one-second midpoint at/after the bar close. Forward paths are
measurement only; this script does not simulate queue position or real fills.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import duckdb

SRC=Path("q3-source/q3_joined.parquet")
OUT=Path("research-output/exp0043-opportunity-catalogue")
OUT.mkdir(parents=True,exist_ok=True)
HORIZONS={"1m":60,"3m":180,"5m":300,"15m":900,"30m":1800,"60m":3600,"120m":7200,"180m":10800}

def load_panel(path:Path):
    con=duckdb.connect()
    con.execute("SET memory_limit='5GB'")
    con.execute("SET threads=2")
    p=str(path.resolve()).replace("'","''")
    d=con.execute(f"""
      SELECT CAST(sec AS BIGINT) sec, CAST(mid AS DOUBLE) mid,
        CAST(spread_bps AS DOUBLE) spread_bps,
        CAST(signed_flow AS DOUBLE) signed_flow,
        CAST(total_flow AS DOUBLE) total_flow,
        CAST(trade_count AS BIGINT) trade_count,
        CAST(FLOOR(sec/300.0)*300 AS BIGINT) bar_start
      FROM read_parquet('{p}')
      WHERE mid>0 AND isfinite(mid)
      ORDER BY sec
    """).fetchdf()
    b=con.execute(f"""
      SELECT CAST(FLOOR(sec/300.0)*300 AS BIGINT) bar_start,
        COUNT(*) n_seconds, MIN(sec) first_sec, MAX(sec) last_sec,
        arg_min(mid,sec) open, MAX(mid) high, MIN(mid) low, arg_max(mid,sec) close,
        AVG(spread_bps) mean_spread_bps,
        SUM(signed_flow) signed_flow, SUM(total_flow) total_flow,
        SUM(trade_count) trade_count
      FROM read_parquet('{p}')
      WHERE mid>0 AND isfinite(mid)
      GROUP BY 1 ORDER BY 1
    """).fetchdf()
    con.close()
    b=b[(b.n_seconds>=270)&(b.first_sec<=b.bar_start+10)&(b.last_sec>=b.bar_start+290)].copy()
    b=b.sort_values("bar_start").reset_index(drop=True)
    b["segment"]=(b.bar_start.diff().fillna(300)!=300).cumsum()
    b["bar_range_bps"]=(b.high-b.low)/b.close*1e4
    b["ret_bps"]=np.log(b.close/b.open)*1e4
    b["flow_imbalance"]=b.signed_flow/b.total_flow.replace(0,np.nan)
    # Strictly prior completed bars: shift before every rolling reference.
    g=b.groupby("segment",sort=False)
    b["prior_12_high"]=g.high.transform(lambda s:s.shift(1).rolling(12,min_periods=12).max())
    b["prior_12_low"]=g.low.transform(lambda s:s.shift(1).rolling(12,min_periods=12).min())
    b["prior_6_range_bps"]=g.bar_range_bps.transform(lambda s:s.shift(1).rolling(6,min_periods=6).mean())
    b["prior_12_absret"]=g.ret_bps.transform(lambda s:s.shift(1).rolling(12,min_periods=12).mean())
    b["bar_close_sec"]=b.bar_start+300
    return d,b

def build_events(d,b):
    # Events are independent labels, not preselected winning trades.
    rows=[]
    for i,r in b.iterrows():
        if not np.isfinite(r.prior_12_high) or not np.isfinite(r.prior_12_low): continue
        prev=b.iloc[i-1] if i>0 and b.iloc[i-1].segment==r.segment else None
        if prev is None: continue
        common={"signal_bar_start":int(r.bar_start),"signal_close_sec":int(r.bar_close_sec),
          "signal_close_mid":float(r.close),"prior_12_high":float(r.prior_12_high),
          "prior_12_low":float(r.prior_12_low),"prior_6_range_bps":float(r.prior_6_range_bps),
          "signal_flow_imbalance":float(r.flow_imbalance) if pd.notna(r.flow_imbalance) else None,
          "signal_spread_bps":float(r.mean_spread_bps) if pd.notna(r.mean_spread_bps) else None}
        # Breakout: close outside a range built exclusively from the previous 12 bars.
        if r.close>r.prior_12_high and prev.close<=prev.prior_12_high:
            rows.append({**common,"family":"12bar_range_breakout","direction":"long","reference_level":float(r.prior_12_high)})
        if r.close<r.prior_12_low and prev.close>=prev.prior_12_low:
            rows.append({**common,"family":"12bar_range_breakdown","direction":"short","reference_level":float(r.prior_12_low)})
        # Range-edge rejection: price trades through a prior boundary but closes back inside.
        if r.high>r.prior_12_high and r.close<r.prior_12_high:
            rows.append({**common,"family":"12bar_high_rejection","direction":"short","reference_level":float(r.prior_12_high)})
        if r.low<r.prior_12_low and r.close>r.prior_12_low:
            rows.append({**common,"family":"12bar_low_rejection","direction":"long","reference_level":float(r.prior_12_low)})
        # Volatility expansion is a context label only; direction comes from candle close.
        if pd.notna(r.prior_6_range_bps) and r.bar_range_bps>1.8*r.prior_6_range_bps:
            if r.close>r.open:
                rows.append({**common,"family":"range_expansion_context","direction":"long","reference_level":float(r.open)})
            elif r.close<r.open:
                rows.append({**common,"family":"range_expansion_context","direction":"short","reference_level":float(r.open)})
    ev=pd.DataFrame(rows)
    if ev.empty: raise ValueError("No candidate events; inspect source coverage/schema")
    # Deterministic one event per family/direction/bar; no future-based de-duplication.
    ev=ev.drop_duplicates(["signal_bar_start","family","direction"]).sort_values(["signal_bar_start","family","direction"]).reset_index(drop=True)
    sec=d.sec.to_numpy(dtype=np.int64); mid=d.mid.to_numpy(dtype=float)
    out=[]
    for _,e in ev.iterrows():
        entry_sec=int(e.signal_close_sec)
        ix=int(np.searchsorted(sec,entry_sec,side="left"))
        if ix>=len(sec) or sec[ix]-entry_sec>2: continue
        entry=float(mid[ix]); sign=1 if e.direction=="long" else -1
        # Structural stop at the opposite edge of the prior 12-bar range.
        stop=float(e.prior_12_low if sign==1 else e.prior_12_high)
        risk=abs(entry-stop)/entry*1e4
        if not np.isfinite(risk) or risk<=0: continue
        row={**e.to_dict(),"entry_sec":int(sec[ix]),"entry_delay_sec":int(sec[ix]-entry_sec),
             "entry_mid":entry,"initial_stop_mid":stop,"initial_risk_bps":risk}
        for label,nsec in HORIZONS.items():
            end=int(np.searchsorted(sec,sec[ix]+nsec,side="right"))
            path=mid[ix:end]
            if len(path)<max(2,int(nsec*.90)):
                row[f"{label}_coverage"]="incomplete"; continue
            signed=(path/entry-1)*1e4*sign
            row[f"mfe_{label}_R"]=float(np.max(signed)/risk)
            row[f"mae_{label}_R"]=float(np.min(signed)/risk)
            row[f"mfe_{label}_bps"]=float(np.max(signed))
            row[f"mae_{label}_bps"]=float(np.min(signed))
            row[f"end_{label}_bps"]=float(signed[-1])
            row[f"{label}_coverage"]="ok"
        out.append(row)
    return pd.DataFrame(out)

def main():
    if not SRC.exists(): raise FileNotFoundError(f"Missing {SRC}")
    seconds,bars=load_panel(SRC)
    events=build_events(seconds,bars)
    events.to_parquet(OUT/"opportunity_catalogue.parquet",index=False)
    events.to_csv(OUT/"opportunity_catalogue.csv",index=False)
    summary=[]
    for keys,g in events.groupby(["family","direction"],dropna=False):
        z={"family":keys[0],"direction":keys[1],"events":len(g),
           "utc_dates":int(pd.to_datetime(g.signal_bar_start,unit="s",utc=True).dt.date.nunique()),
           "median_initial_risk_bps":float(g.initial_risk_bps.median())}
        for hz in HORIZONS:
            c=f"mfe_{hz}_R"; m=f"mae_{hz}_R"; end=f"end_{hz}_bps"
            if c in g:
                z[f"{hz}_median_mfe_R"]=float(g[c].median())
                z[f"{hz}_median_mae_R"]=float(g[m].median())
                z[f"{hz}_median_end_bps"]=float(g[end].median())
                z[f"{hz}_share_reach_1R"]=float((g[c]>=1).mean())
                z[f"{hz}_share_reach_2R"]=float((g[c]>=2).mean())
                z[f"{hz}_share_reach_3R"]=float((g[c]>=3).mean())
        summary.append(z)
    s=pd.DataFrame(summary).sort_values(["family","direction"])
    s.to_csv(OUT/"family_summary.csv",index=False)
    meta={"experiment":"EXP-0043","source":str(SRC),"seconds":len(seconds),
      "complete_5m_bars":len(bars),"candidate_events":len(events),
      "first_sec":int(seconds.sec.min()),"last_sec":int(seconds.sec.max()),
      "entry":"first observed midpoint at/after completed 5m close; maximum 2s delay",
      "caveat":"midpoint path outcomes only; no queue/fill/fees/impact; overlapping events retained and must be clustered/purged before inference",
      "horizons_seconds":HORIZONS}
    (OUT/"coverage_and_method.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps(meta,indent=2)); print(s.to_string(index=False))

if __name__=="__main__": main()
