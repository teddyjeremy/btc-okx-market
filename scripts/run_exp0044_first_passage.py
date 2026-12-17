from __future__ import annotations
"""EXP-0044: first-passage target/stop ordering for EXP-0043 candidates."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scripts.build_exp0043_opportunity_catalogue import load_panel, build_events

SRC=Path("q3-source/q3_joined.parquet")
OUT=Path("research-output/exp0044-first-passage")
OUT.mkdir(parents=True,exist_ok=True)
HORIZONS={"15m":900,"30m":1800,"60m":3600,"120m":7200,"180m":10800}
TARGETS=(1.0,2.0,3.0)
STOPS=(1.0,1.5,2.0)

def main():
    if not SRC.exists(): raise FileNotFoundError(SRC)
    seconds,bars=load_panel(SRC)
    events=build_events(seconds,bars)
    sec=seconds.sec.to_numpy(dtype=np.int64)
    mid=seconds.mid.to_numpy(dtype=float)
    out=[]
    for _,e in events.iterrows():
        ix=int(np.searchsorted(sec,int(e.entry_sec),side="left"))
        if ix>=len(sec): continue
        entry=float(e.entry_mid); sign=1 if e.direction=="long" else -1
        risk=float(e.initial_risk_bps)
        base={"signal_bar_start":int(e.signal_bar_start),"entry_sec":int(e.entry_sec),
              "family":e.family,"direction":e.direction,"initial_risk_bps":risk}
        for hz,secs in HORIZONS.items():
            end=int(np.searchsorted(sec,sec[ix]+secs,side="right"))
            path=mid[ix:end]
            if len(path)<max(2,int(secs*.90)):
                continue
            signed=(path/entry-1)*1e4*sign
            for target in TARGETS:
                for stop in STOPS:
                    hit_t=np.flatnonzero(signed>=target*risk)
                    hit_s=np.flatnonzero(signed<=-stop*risk)
                    ti=int(hit_t[0]) if len(hit_t) else None
                    si=int(hit_s[0]) if len(hit_s) else None
                    if ti is None and si is None: outcome="neither"
                    elif ti is not None and si is None: outcome="target_first"
                    elif ti is None and si is not None: outcome="stop_first"
                    elif ti<si: outcome="target_first"
                    elif si<ti: outcome="stop_first"
                    else: outcome="same_second_ambiguous"
                    first=min([x for x in (ti,si) if x is not None],default=None)
                    out.append({**base,"horizon":hz,"target_R":target,"stop_R":stop,
                      "outcome":outcome,"target_hit_sec":int(sec[ix+ti]) if ti is not None else None,
                      "stop_hit_sec":int(sec[ix+si]) if si is not None else None,
                      "first_barrier_sec":int(sec[ix+first]) if first is not None else None,
                      "first_barrier_delay_sec":int(sec[ix+first]-sec[ix]) if first is not None else None})
    df=pd.DataFrame(out)
    df.to_csv(OUT/"first_passage_events.csv",index=False)
    df.to_parquet(OUT/"first_passage_events.parquet",index=False)
    df["utc_date"]=pd.to_datetime(df.signal_bar_start,unit="s",utc=True).dt.strftime("%Y-%m-%d")
    summary=(df.groupby(["family","direction","horizon","target_R","stop_R","outcome"])
       .size().unstack(fill_value=0).reset_index())
    for col in ["target_first","stop_first","neither","same_second_ambiguous"]:
        if col not in summary: summary[col]=0
    totals=summary[["target_first","stop_first","neither","same_second_ambiguous"]].sum(axis=1)
    summary["n"]=totals
    for col in ["target_first","stop_first","neither","same_second_ambiguous"]:
        summary[col+"_share"]=summary[col]/totals.replace(0,np.nan)
    summary.to_csv(OUT/"first_passage_summary.csv",index=False)
    # Daily rates retained so uncertainty can be estimated by date, not event-level iid assumptions.
    daily=(df.assign(utc_date=pd.to_datetime(df.signal_bar_start,unit="s",utc=True).dt.strftime("%Y-%m-%d"))
       .groupby(["family","direction","horizon","target_R","stop_R","utc_date","outcome"])
       .size().unstack(fill_value=0).reset_index())
    daily.to_csv(OUT/"daily_first_passage_counts.csv",index=False)
    meta={"experiment":"EXP-0044","source":str(SRC),"candidate_events":int(events.shape[0]),
      "first_passage_rows":int(len(df)),"horizons_seconds":HORIZONS,
      "targets_R":TARGETS,"stops_R":STOPS,
      "same_second_policy":"ambiguous; one-second midpoint sampling cannot resolve intrasecond barrier order",
      "caveat":"midpoint threshold ordering only; not executable fills, costs, spread, impact, queue or funding"}
    (OUT/"coverage_and_method.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps(meta,indent=2))
    print(summary.to_string(index=False))

if __name__=="__main__": main()
