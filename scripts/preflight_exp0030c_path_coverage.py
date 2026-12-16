#!/usr/bin/env python3
"""EXP-0030C preflight: audit one-second executable-path coverage for causal profile events."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

EVENTS=Path("input/reference_events.csv")
SOURCE=Path("input/q3_joined.parquet")
OUT=Path("research-output/exp0030c-path-preflight")
PROFILE_REFS=[f"vp_{tf}_normal_{part}_price" for tf in ("1h","4h","24h") for part in ("poc","vah","val")]
HORIZON_SEC=180*60
MAX_ALLOWED_GAP_SEC=2

class MaxTree:
    def __init__(self, values):
        n=1
        while n<len(values): n*=2
        self.n=n
        self.t=np.zeros(2*n,dtype=np.int32)
        self.t[n:n+len(values)]=values
        for i in range(n-1,0,-1): self.t[i]=max(self.t[2*i],self.t[2*i+1])
    def query(self,left,right):
        left+=self.n; right+=self.n
        ans=0
        while left<right:
            if left&1: ans=max(ans,int(self.t[left])); left+=1
            if right&1: right-=1; ans=max(ans,int(self.t[right]))
            left//=2; right//=2
        return ans

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    ev=pd.read_csv(EVENTS,low_memory=False)
    ev=ev[ev.reference.isin(PROFILE_REFS) & ev.event.isin(["touch","cross_up","cross_down","failed_up","failed_down"])].copy()
    ev["close_ms"]=pd.to_numeric(ev.close_ms,errors="raise").astype("int64")
    ev=ev.drop_duplicates(["close_ms","reference","event","direction"]).sort_values("close_ms").reset_index(drop=True)
    s=pd.read_parquet(SOURCE,columns=["sec","mid","spread_bps"])
    s=s.dropna(subset=["sec","mid","spread_bps"]).copy()
    s["sec"]=pd.to_numeric(s.sec,errors="raise").astype("int64")
    s=s.sort_values("sec").drop_duplicates("sec").reset_index(drop=True)
    sec=s.sec.to_numpy(dtype=np.int64)
    if len(sec)<100000: raise RuntimeError(f"Unexpectedly small one-second source: {len(sec)}")
    gaps=np.diff(sec)
    gap_counts={"gt1s":int((gaps>1).sum()),"gt2s":int((gaps>2).sum()),"gt5s":int((gaps>5).sum()),"gt60s":int((gaps>60).sum())}
    prefix=np.r_[0,np.cumsum(gaps>MAX_ALLOWED_GAP_SEC,dtype=np.int64)]
    tree=MaxTree(gaps.astype(np.int32))
    rows=[]
    for r in ev.itertuples(index=False):
        decision=int(r.close_ms//1000)
        i=int(np.searchsorted(sec,decision,side="right"))
        if i>=len(sec):
            rows.append({"close_ms":int(r.close_ms),"reference":r.reference,"event":r.event,"direction":r.direction,"entry_delay_sec":None,"full_180m":False,"max_gap_180m_sec":None,"gaps_gt2s_180m":None,"path_eligible":False,"reason":"no_next_quote"})
            continue
        delay=int(sec[i]-decision)
        target=decision+HORIZON_SEC
        j=int(np.searchsorted(sec,target,side="left"))
        full=bool(j<len(sec) and sec[j]>=target)
        if not full:
            rows.append({"close_ms":int(r.close_ms),"reference":r.reference,"event":r.event,"direction":r.direction,"entry_delay_sec":delay,"full_180m":False,"max_gap_180m_sec":None,"gaps_gt2s_180m":None,"path_eligible":False,"reason":"insufficient_forward_coverage"})
            continue
        # Gaps in [i,j] describe the complete post-entry path through the 180m endpoint.
        maxgap=tree.query(i,j)
        ngaps=int(prefix[j]-prefix[i])
        eligible=bool(delay<=5 and maxgap<=MAX_ALLOWED_GAP_SEC)
        rows.append({"close_ms":int(r.close_ms),"reference":r.reference,"event":r.event,"direction":r.direction,
            "entry_delay_sec":delay,"full_180m":True,"max_gap_180m_sec":maxgap,"gaps_gt2s_180m":ngaps,
            "path_eligible":eligible,"reason":"eligible" if eligible else ("entry_delay_gt5s" if delay>5 else "path_gap_gt2s")})
    audit=pd.DataFrame(rows)
    audit.to_csv(OUT/"event_path_coverage.csv",index=False)
    grouped=audit.groupby(["reference","event","direction"],dropna=False).agg(
        events=("close_ms","size"),full_180m=("full_180m","sum"),path_eligible=("path_eligible","sum"),
        median_entry_delay_sec=("entry_delay_sec","median"),max_gap_p95=("max_gap_180m_sec",lambda x:float(x.quantile(.95)) if x.notna().any() else None)
    ).reset_index()
    grouped.to_csv(OUT/"coverage_by_reference_event_direction.csv",index=False)
    meta={
      "experiment":"EXP-0030C one-second path-coverage preflight",
      "source":"Q3 joined one-second book/trade artifact; sec/mid/spread_bps; sampled marketable quotes are still estimates, not guaranteed fills",
      "source_rows":int(len(s)),"source_first_utc":str(pd.to_datetime(sec[0],unit="s",utc=True)),
      "source_last_utc":str(pd.to_datetime(sec[-1],unit="s",utc=True)),
      "source_unique_seconds":int(len(sec)),"source_gap_count":int(len(gaps)),
      "source_gap_seconds":{"median":float(np.median(gaps)),"p95":float(np.quantile(gaps,.95)),"p99":float(np.quantile(gaps,.99)),"max":int(gaps.max()),**gap_counts},
      "events":int(len(audit)),"unique_event_timestamps":int(audit.close_ms.nunique()),
      "full_180m_paths":int(audit.full_180m.sum()),"eligible_paths":int(audit.path_eligible.sum()),
      "eligibility":"next observed second within 5 seconds; complete 180-minute forward path; no inter-observation gap above 2 seconds",
      "event_window_utc":{"first":str(pd.to_datetime(audit.close_ms.min(),unit="ms",utc=True)),"last":str(pd.to_datetime(audit.close_ms.max(),unit="ms",utc=True))},
      "limitations":["This is coverage only, not a strategy result.","A one-second sampled quote is not proof of queue position or fill.","October is discovery only; October 21-31 is already inspected and is not a holdout.","No institutional identity or intent is inferred."]
    }
    (OUT/"metadata.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps(meta,indent=2),flush=True)

if __name__=="__main__": main()
