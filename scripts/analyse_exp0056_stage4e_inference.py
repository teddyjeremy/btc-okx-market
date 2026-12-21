#!/usr/bin/env python3
"""EXP-0056 Stage 4E paired date-cluster inference on frozen Stage 4D artifact."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd

ARTIFACT_ROOT=Path("artifact")
INPUT_CANDIDATES=list(ARTIFACT_ROOT.rglob("event_control_outcomes.csv"))
if len(INPUT_CANDIDATES)!=1:
    raise RuntimeError(f"Expected exactly one event_control_outcomes.csv in downloaded Stage4D artifact; found {len(INPUT_CANDIDATES)}: {INPUT_CANDIDATES}")
INPUT=INPUT_CANDIDATES[0]
OUT=Path("research-output/exp0056-stage4e-inference")
SEED=5604
B=20000

def bh(p):
    p=np.asarray(p,float); n=len(p); order=np.argsort(p); q=np.empty(n); prev=1.
    for rank in range(n-1,-1,-1):
        idx=order[rank]; prev=min(prev,p[idx]*n/(rank+1)); q[idx]=prev
    return q

def cluster_boot(x, rng):
    # x has one row per matched pair with date and paired event-control difference.
    dates=x.date.unique()
    if len(dates)<5: return None,None
    grouped={d:x.loc[x.date==d,"diff"].to_numpy(float) for d in dates}
    draws=np.empty(B)
    for b in range(B):
        chosen=rng.choice(dates,size=len(dates),replace=True)
        vals=np.concatenate([grouped[d] for d in chosen])
        draws[b]=np.nanmean(vals)
    return np.nanpercentile(draws,[2.5,97.5]).tolist(),draws

def main():
    if not INPUT.exists(): raise FileNotFoundError(INPUT)
    OUT.mkdir(parents=True,exist_ok=True)
    d=pd.read_csv(INPUT)
    if len(d)!=500 or d.pair_id.nunique()!=250: raise RuntimeError("Stage4D artifact does not contain exactly 250 matched pairs/500 paths")
    d["date"]=pd.to_datetime(d.start_sec,unit="s",utc=True).dt.strftime("%Y-%m-%d")
    wide=d.pivot(index=["pair_id","side_band","date"],columns="role",values="first_passage").reset_index()
    rows=[]; rng=np.random.default_rng(SEED)
    # Categorical first-passage rates: use all matched pairs; no-touch is its own outcome.
    for period,lo,hi in [("development","2026-10-01","2026-10-20"),("diagnostic","2026-10-21","2026-10-31"),("all_october","2026-10-01","2026-10-31")]:
      for sb in sorted(d.side_band.unique()):
        z=wide[(wide.side_band==sb)&(wide.date>=lo)&(wide.date<=hi)]
        if z.empty: continue
        for outcome in ("traversal","rejection","no_touch_60m"):
          ev=(z["event"]==outcome).astype(float)
          co=(z["control"]==outcome).astype(float)
          tmp=pd.DataFrame({"date":z.date.to_numpy(),"diff":(ev-co).to_numpy()})
          ci,draws=cluster_boot(tmp,rng)
          obs=float(tmp["diff"].mean())
          # Null-centered two-sided date-cluster bootstrap test: shift bootstrap deviations by the observed paired mean before testing zero.
          centered=draws-obs if draws is not None else None
          p=float(min(1,2*min((np.sum(centered<=0)+1)/(B+1),(np.sum(centered>=0)+1)/(B+1)))) if centered is not None else None
          rows.append({"period":period,"side_band":sb,"metric":f"first_passage_{outcome}_rate","n_pairs":len(z),"n_dates":z.date.nunique(),"event_rate":float(ev.mean()),"control_rate":float(co.mean()),"paired_difference":obs,"ci_low":ci[0] if ci else None,"ci_high":ci[1] if ci else None,"p_cluster_boot":p})
        # Conditional rejection/traversal among pairs where both sides touched and resolved.
        evfp=z["event"]; cofp=z["control"]
        eligible=evfp.isin(["rejection","traversal"]) & cofp.isin(["rejection","traversal"])
        zz=z.loc[eligible]
        if len(zz):
          for outcome in ("traversal","rejection"):
            ev=(zz["event"]==outcome).astype(float); co=(zz["control"]==outcome).astype(float)
            tmp=pd.DataFrame({"date":zz.date.to_numpy(),"diff":(ev-co).to_numpy()})
            ci,draws=cluster_boot(tmp,rng); obs=float(tmp["diff"].mean())
            centered=draws-obs if draws is not None else None
            p=float(min(1,2*min((np.sum(centered<=0)+1)/(B+1),(np.sum(centered>=0)+1)/(B+1)))) if centered is not None else None
            rows.append({"period":period,"side_band":sb,"metric":f"conditional_{outcome}_rate_both_resolved","n_pairs":len(zz),"n_dates":zz.date.nunique(),"event_rate":float(ev.mean()),"control_rate":float(co.mean()),"paired_difference":obs,"ci_low":ci[0] if ci else None,"ci_high":ci[1] if ci else None,"p_cluster_boot":p})
        # Continuous paired return paths from event/control origins.
        for col in [f"start_ret_{h}m_bps" for h in (5,15,30,60)]+[f"touch_ret_{h}m_bps" for h in (5,15,30,60)]+["post_touch_mfe_bps","post_touch_mae_bps"]:
          q=d[(d.side_band==sb)&(pd.to_datetime(d.start_sec,unit="s",utc=True).dt.strftime("%Y-%m-%d").between(lo,hi))]
          v=q.pivot(index=["pair_id","date"],columns="role",values=col).dropna()
          if v.empty: continue
          tmp=pd.DataFrame({"date":v.index.get_level_values("date"),"diff":(v["event"]-v["control"]).to_numpy()})
          ci,draws=cluster_boot(tmp,rng); obs=float(tmp["diff"].mean())
          centered=draws-obs if draws is not None else None
          p=float(min(1,2*min((np.sum(centered<=0)+1)/(B+1),(np.sum(centered>=0)+1)/(B+1)))) if centered is not None else None
          rows.append({"period":period,"side_band":sb,"metric":col,"n_pairs":len(v),"n_dates":tmp.date.nunique(),"event_rate":None,"control_rate":None,"paired_difference":obs,"ci_low":ci[0] if ci else None,"ci_high":ci[1] if ci else None,"p_cluster_boot":p})
    out=pd.DataFrame(rows)
    # Multiplicity adjustment is performed separately for each period across the complete side-band/metric family.
    out["q_bh"]=np.nan
    for period,g in out.groupby("period"):
      valid=g.p_cluster_boot.notna()
      if valid.any(): out.loc[g.index[valid],"q_bh"]=bh(g.loc[valid,"p_cluster_boot"].to_numpy())
    out.to_csv(OUT/"paired_date_cluster_tests.csv",index=False)
    summary={"experiment":"EXP-0056 Stage 4E paired date-cluster inference",
      "source":"Frozen Stage4D artifact from workflow run 50853157193; no re-selection or outcome tuning.",
      "pairs":250,"paths":500,"bootstrap_replicates":B,"seed":SEED,
      "cluster_unit":"UTC date; resample dates with replacement, retaining all paired differences on each sampled date.",
      "multiplicity":"Benjamini-Hochberg within each period across all tested side-band × outcome/horizon metrics.",
      "periods":{p:{"tests":int((out.period==p).sum()),"q_below_0_05":int(((out.period==p)&(out.q_bh<.05)).sum())} for p in out.period.unique()},
      "limitations":["The diagnostic dates are not a pristine untouched holdout; they are reported separately and cannot be used to tune the discovery result.",
      "Outcomes are observed midpoint paths, not executable fills, queue priority, or net P&L.",
      "Date-cluster bootstrap inference with only 20 development dates has limited precision.",
      "A p-value is a bootstrap tail estimate; interpret together with effect size, interval, and BH-adjusted q value."]}
    (OUT/"metadata.json").write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2),flush=True)
    print(out.sort_values(["period","q_bh"]).to_string(index=False),flush=True)
if __name__=="__main__": main()
