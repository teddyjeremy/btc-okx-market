from pathlib import Path
import json
import numpy as np
import pandas as pd
import duckdb

OUT=Path("research-output/exp0050-transition-audit"); OUT.mkdir(parents=True,exist_ok=True)
FAMILIES={"12bar_high_rejection":"short","12bar_low_rejection":"long","12bar_range_breakdown":"short","12bar_range_breakout":"long"}
RISK_FLOOR_BPS=2.0
TICK_SIZE=0.1
COST_RT_BPS=4.0
HORIZON=3600
EVENT_SPACING=10800
CONTROL_SPACING=3600
BOOTSTRAPS=4000
SEED=5050

def idx(sec,t): return int(np.searchsorted(sec,int(t),side="left"))

def load_panel(q3,flow):
    con=duckdb.connect(); con.execute("SET memory_limit='6GB'"); con.execute("SET threads=2")
    q=str(Path(q3).resolve()).replace("'","''"); f=str(Path(flow).resolve()).replace("'","''")
    d=con.execute(f"""SELECT b.sec::BIGINT sec,b.mid::DOUBLE mid,b.spread_bps::DOUBLE spread,
      b.bid_depth_10::DOUBLE bid10,b.ask_depth_10::DOUBLE ask10,
      coalesce(t.buy0,0)-coalesce(t.sell0,0) f0
      FROM read_parquet('{q}') b LEFT JOIN read_parquet('{f}') t USING(sec)
      WHERE b.mid>0 ORDER BY b.sec""").fetchdf()
    con.close()
    return d.drop_duplicates("sec").sort_values("sec").reset_index(drop=True)

def volatility5(sec,mid):
    out=np.full(len(sec),np.nan); lp=np.log(mid)
    for i in range(1,len(sec)):
        j=idx(sec,sec[i]-300)
        if j<i and sec[j]-(sec[i]-300)<=2:
            r=np.diff(lp[j:i+1])
            if len(r)>=30: out[i]=float(np.std(r,ddof=1)*1e4)
    return out

def barrier(path,s,risk):
    x=(path/path[0]-1)*1e4*s
    t=np.flatnonzero(x>=risk); st=np.flatnonzero(x<=-risk)
    if len(t) and (not len(st) or t[0]<st[0]): first="target_first"
    elif len(st) and (not len(t) or st[0]<t[0]): first="stop_first"
    elif len(t) and len(st): first="same_second"
    else: first="neither_60m"
    return first,float(x.max()),float(x.min())

def outcome(d,i,direction,rawrisk):
    sec=d.sec.to_numpy(); mid=d.mid.to_numpy(); spr=d.spread.to_numpy(); s=1 if direction=="long" else -1
    j=idx(sec,sec[i]+HORIZON); a=idx(sec,sec[i]-30); b=idx(sec,sec[i]+30); a31=idx(sec,sec[i]-31)
    if j>=len(d) or sec[j]-(sec[i]+HORIZON)>2 or a31>=i or a>=i or b>=len(d): return None
    if sec[a31]-(sec[i]-31)>2 or sec[a]-(sec[i]-30)>2 or sec[b]-(sec[i]+30)>2: return None
    risk=max(float(rawrisk),RISK_FLOOR_BPS,2*TICK_SIZE/mid[i]*1e4,2*float(spr[i]))
    first,mfe,mae=barrier(mid[i:j+1],s,risk)
    net=float(np.log(mid[j]/mid[i])*1e4*s-(spr[i]+spr[j])/2-COST_RT_BPS)
    pre=float(d.f0.iloc[a:i].sum()*s); post=float(d.f0.iloc[i+1:b+1].sum()*s)
    return dict(first=first,mfe_bps=mfe,mae_bps=mae,mfe_R=mfe/risk,mae_R=mae/risk,
      applied_risk_bps=risk,terminal_net_bps=net,preflow_dir=pre,postflow_dir=post,
      flow_flip=bool(pre*post<0),prereturn_dir_bps=float(np.log(mid[i-1]/mid[a31])*1e4*s),
      postreturn_dir_bps=float(np.log(mid[b]/mid[i])*1e4*s),
      opposing_depth_change30=(float((d.ask10.iloc[b] if s>0 else d.bid10.iloc[b])/
      (d.ask10.iloc[i-1] if s>0 else d.bid10.iloc[i-1])-1) if (d.ask10.iloc[i-1] if s>0 else d.bid10.iloc[i-1])>0 else np.nan))

def bh(p):
    p=np.asarray(p,float); n=len(p); order=np.argsort(p); q=np.empty(n); run=1.0
    for k in range(n-1,-1,-1):
        ix=order[k]; run=min(run,p[ix]*n/(k+1)); q[ix]=run
    return q

def cluster_boot(g):
    days=sorted(g.date.unique()); groups={x:g.loc[g.date==x,"diff_bps"].to_numpy() for x in days}
    rng=np.random.default_rng(SEED); draws=np.empty(BOOTSTRAPS)
    for b in range(BOOTSTRAPS):
        sample=rng.choice(days,size=len(days),replace=True)
        v=[groups[x] for x in sample if len(groups[x])]
        draws[b]=np.concatenate(v).mean() if v else np.nan
    lo,hi=np.nanquantile(draws,[.025,.975])
    p=min(1.,2*min(float(np.mean(draws<=0)),float(np.mean(draws>=0))))
    return float(g.diff_bps.mean()),float(lo),float(hi),p,len(days)

def main():
    q3=next(Path("q3-source").rglob("q3_joined.parquet"))
    evfile=next(Path("exp0049-source").rglob("event_ledger.csv"))
    flowfile=next(Path("exp0049-source").rglob("source0.parquet"))
    d=load_panel(q3,flowfile); sec=d.sec.to_numpy(); mid=d.mid.to_numpy(); vol=volatility5(sec,mid)
    original=pd.read_csv(evfile); original_n=len(original)
    original=original[original.family.isin(FAMILIES)].copy()
    original["direction"]=original.family.map(FAMILIES)
    dt=pd.to_datetime(original.sec,unit="s",utc=True); original["date"]=dt.dt.strftime("%Y-%m-%d")
    original["tod"]=dt.dt.hour*60+dt.dt.minute
    original_by_family={f:np.sort(g.sec.to_numpy(dtype=np.int64)) for f,g in original.groupby("family")}
    # One event per family per 3h block; other families remain separate and are day-clustered.
    chosen=[]
    for fam,g in original.sort_values("sec").groupby("family",sort=True):
        last=-10**18
        for r in g.itertuples():
            if int(r.sec)-last>=EVENT_SPACING:
                chosen.append(r); last=int(r.sec)
    ev=pd.DataFrame([r._asdict() for r in chosen]).sort_values("sec")
    ev["i"]=ev.sec.map(lambda t:idx(sec,t))
    ev=ev[(ev.i<len(sec))&(ev.i>=301)].copy()
    ev=ev[ev.apply(lambda r:sec[int(r.i)]==int(r.sec) and idx(sec,int(r.sec)+HORIZON)<len(sec)
        and sec[idx(sec,int(r.sec)+HORIZON)]-(int(r.sec)+HORIZON)<=2,axis=1)].copy()
    ev["vol5"]=ev.i.map(lambda i:vol[int(i)]); ev=ev[np.isfinite(ev.vol5)].copy()

    # Candidate controls on completed 5m grid; date-specific quintiles use prior 5m volatility.
    grid=[]
    for t in range(((int(sec[0])+299)//300)*300,int(sec[-1])-HORIZON,300):
        i=idx(sec,t); j=idx(sec,t+HORIZON)
        if i<301 or i>=len(sec) or j>=len(sec) or abs(sec[i]-t)>2 or sec[j]-(t+HORIZON)>2 or not np.isfinite(vol[i]): continue
        actual=int(sec[i]); z=pd.to_datetime(actual,unit="s",utc=True)
        grid.append((actual,i,z.strftime("%Y-%m-%d"),z.hour*60+z.minute,float(vol[i])))
    c=pd.DataFrame(grid,columns=["sec","i","date","tod","vol5"])
    if c.empty: raise RuntimeError("No valid 5m control candidates")
    c["vol_q"]=c.groupby("date").vol5.transform(lambda x:pd.qcut(x.rank(method="first"),5,labels=False,duplicates="drop"))
    ev["vol_q"]=ev.apply(lambda r:int(c.loc[c.date.eq(r.date),"vol_q"].iloc[
        (c.loc[c.date.eq(r.date),"vol5"]-r.vol5).abs().argmin()]),axis=1)

    erows=[]
    for r in ev.itertuples():
        i=int(r.i); o=outcome(d,i,r.direction,float(r.risk_bps))
        if o is not None:
            erows.append(dict(event_id=r.id,family=r.family,direction=r.direction,sec=int(r.sec),
                date=r.date,tod=int(r.tod),vol_q=int(r.vol_q),raw_risk_bps=float(r.risk_bps),
                spread_pre_bps=float(d.spread.iloc[i-1]),**o))
    events=pd.DataFrame(erows)
    if events.empty: raise RuntimeError("No events survived data continuity checks")

    c["preflow"]=np.nan; c["prereturn"]=np.nan; c["spread"]=np.nan
    for k,r in c.iterrows():
        i=int(r.i); a=idx(sec,int(r.sec)-30); a31=idx(sec,int(r.sec)-31)
        if a31>=i or a>=i or sec[a31]-(int(r.sec)-31)>2 or sec[a]-(int(r.sec)-30)>2: continue
        c.loc[k,"preflow"]=float(d.f0.iloc[a:i].sum())
        c.loc[k,"prereturn"]=float(np.log(mid[i-1]/mid[a31])*1e4)
        c.loc[k,"spread"]=float(d.spread.iloc[i-1])
    c=c.dropna(subset=["preflow","prereturn","spread"]).copy()
    if c.empty: raise RuntimeError("No control candidates with valid pre-context")
    scales={k:max(float(c[k].std()),1e-6) for k in ["preflow","prereturn","spread"]}
    used={f:[] for f in FAMILIES}; cr=[]; pairs=[]; eligible_by_family={}
    for e in events.itertuples():
        fam=e.family; original_times=original_by_family[fam]
        # A control's 60m forward window must contain no original same-family event.
        # It must also not overlap a retained same-family event's 60m outcome window.
        pool=c[(c.date==e.date)&(c.vol_q==e.vol_q)&((c.tod-e.tod).abs()<=120)].copy()
        times=pool.sec.to_numpy(dtype=np.int64)
        npos=np.searchsorted(original_times,times,side="left")
        has_future=np.zeros(len(times),dtype=bool)
        validpos=npos<len(original_times)
        has_future[validpos]=original_times[npos[validpos]]<=times[validpos]+HORIZON
        chosen_times=np.sort(events.loc[events.family==fam,"sec"].to_numpy(dtype=np.int64))
        p=np.searchsorted(chosen_times,times); l=np.maximum(p-1,0); rr=np.minimum(p,len(chosen_times)-1)
        near=np.minimum(abs(times-chosen_times[l]),abs(times-chosen_times[rr]))<HORIZON
        pool=pool.loc[~has_future & ~near].copy()
        eligible_by_family[fam]=eligible_by_family.get(fam,0)+len(pool)
        pool=pool[~pool.sec.map(lambda x:any(abs(int(x)-u)<CONTROL_SPACING for u in used[fam]))]
        if pool.empty: continue
        s=1 if e.direction=="long" else -1
        md=((pool.preflow*s-e.preflow_dir)/scales["preflow"])**2
        md+=((pool.prereturn*s-e.prereturn_dir_bps)/scales["prereturn"])**2
        md+=((pool.spread-e.spread_pre_bps)/scales["spread"])**2
        pool=pool.assign(match_distance=md).nsmallest(2,"match_distance")
        vals=[]
        for x in pool.itertuples():
            o=outcome(d,int(x.i),e.direction,e.raw_risk_bps)
            if o is None: continue
            used[fam].append(int(x.sec)); vals.append(o)
            cr.append(dict(event_id=e.event_id,family=fam,direction=e.direction,
                control_sec=int(x.sec),date=e.date,match_distance=float(x.match_distance),**o))
        if vals:
            pairs.append(dict(event_id=e.event_id,family=fam,direction=e.direction,date=e.date,
                event_net_bps=float(e.terminal_net_bps),
                control_net_bps=float(np.mean([v["terminal_net_bps"] for v in vals])),
                diff_bps=float(e.terminal_net_bps-np.mean([v["terminal_net_bps"] for v in vals])),
                n_controls=len(vals),event_first=e.first))
    controls=pd.DataFrame(cr); pairs=pd.DataFrame(pairs)
    events.to_csv(OUT/"deoverlapped_event_ledger.csv",index=False)
    controls.to_csv(OUT/"volatility_matched_controls.csv",index=False)
    pairs.to_csv(OUT/"paired_event_control_differences.csv",index=False)
    summaries=[]
    for fam,g in events.groupby("family"):
        summaries.append(dict(family=fam,n_events=len(g),target_first=(g.first=="target_first").mean(),
          stop_first=(g.first=="stop_first").mean(),neither=(g.first=="neither_60m").mean(),
          median_raw_risk_bps=g.raw_risk_bps.median(),minimum_raw_risk_bps=g.raw_risk_bps.min(),
          median_applied_risk_bps=g.applied_risk_bps.median(),median_mfe_bps=g.mfe_bps.median(),
          median_mae_bps=g.mae_bps.median(),median_net60_bps=g.terminal_net_bps.median(),
          flow_flip_rate=g.flow_flip.mean(),median_postflow_dir=g.postflow_dir.median(),
          median_postreturn_dir_bps=g.postreturn_dir_bps.median()))
    fam=pd.DataFrame(summaries); fam.to_csv(OUT/"family_outcomes.csv",index=False)
    tests=[]
    if len(pairs):
        for name,g in pairs.groupby("family"):
            mean,lo,hi,p,nd=cluster_boot(g)
            tests.append(dict(family=name,n_pairs=len(g),n_days=nd,mean_event_minus_control_net_bps=mean,
                cluster_boot_ci_low=lo,cluster_boot_ci_high=hi,p_cluster_boot=p))
    test=pd.DataFrame(tests)
    if len(test): test["q_bh"]=bh(test.p_cluster_boot)
    test.to_csv(OUT/"cluster_bootstrap_comparisons.csv",index=False)
    meta=dict(experiment="EXP-0050",panel_seconds=len(d),source0_trade_seconds=len(pd.read_parquet(flowfile)),
      original_catalogue_rows=original_n,selected_deoverlapped_events=len(events),
      matched_event_count=int(pairs.event_id.nunique()) if len(pairs) else 0,
      controls=len(controls),control_coverage_fraction=float(pairs.event_id.nunique()/len(events)) if len(events) else 0,
      eligible_control_candidates_by_family=eligible_by_family,
      event_sampling="one event per family per 3h; event windows within family do not overlap",
      volatility_matching="same UTC date and date-specific completed-5m realized-volatility quintile",
      other_matching="same direction; within +/-120m; nearest signed pre-flow, pre-return and spread",
      control_exclusion="control 60m forward window contains no original same-family event and does not overlap a retained same-family event window; selected controls per family separated by 60m",
      risk_floor_bps=RISK_FLOOR_BPS,tick_size=TICK_SIZE,terminal_cost_assumption_round_trip_bps=COST_RT_BPS,
      bootstrap="UTC-day cluster bootstrap, 4000 resamples; BH correction across available family tests",
      limitations=["Aggregate depth does not identify owners or distinguish cancellations/amendments from executions.",
        "Source-0 trades only; source-1/RPI excluded.","Matched controls are observational, not causal counterfactuals.",
        "First-passage barriers are midpoint observations, not fills.",
        "Terminal net return crosses observed half-spread and assumes 1bp/side fee plus 1bp/side slippage.",
        "OI/positioning not joined; requires coverage-aware lagged join from Oct 13 onward.",
        "Cross-family event windows can overlap; uncertainty is clustered by UTC date.",
        "No promotion without executable next-bid/ask replay and dynamic structural exits."])
    (OUT/"coverage_and_method.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps(meta,indent=2)); print("\nFAMILY OUTCOMES\n",fam.to_string(index=False))
    print("\nCLUSTER COMPARISONS\n",test.to_string(index=False))

if __name__=="__main__": main()
