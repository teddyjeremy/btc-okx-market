from pathlib import Path
import json
import numpy as np
import pandas as pd
import duckdb

OUT=Path("research-output/exp0051-delayed-entry")
OUT.mkdir(parents=True,exist_ok=True)
HORIZON=10800
TICK=0.1
FEE_BPS_SIDE=1.0
SLIP_BPS_SIDE=1.0
BOOT=8000
SEED=51051


def nearest(sec,t):
    return int(np.searchsorted(sec,int(t),side="left"))


def cluster_mean_ci(frame,col,seed=SEED):
    by={d:g[col].to_numpy(float) for d,g in frame.groupby("date")}
    days=sorted(by)
    if not days: return (np.nan,np.nan,np.nan,np.nan,0)
    rng=np.random.default_rng(seed); draws=np.empty(BOOT)
    for k in range(BOOT):
        sample=rng.choice(days,size=len(days),replace=True)
        draws[k]=np.concatenate([by[d] for d in sample]).mean()
    lo,hi=np.quantile(draws,[.025,.975])
    p=min(1.,2*min(float(np.mean(draws<=0)),float(np.mean(draws>=0))))
    return float(frame[col].mean()),float(lo),float(hi),float(p),len(days)


def replay(sec,mid,spread,start_i,entry_risk,reference=None,slip_bps_side=SLIP_BPS_SIDE):
    # All quotes are reconstructed from midpoint +/- half observed spread.
    # For shorts, entry is bid and exit is ask. This is a quote approximation.
    entry=mid[start_i]*(1-spread[start_i]/20000)
    if not np.isfinite(entry) or entry<=0: return None
    risk=float(entry_risk)
    if not np.isfinite(risk) or risk<=0: return None
    structural=(float(reference)+max(2*TICK,2*spread[start_i]/1e4*mid[start_i])) if reference is not None else entry*(1+risk/1e4)
    structural_risk=(structural-entry)/entry*1e4
    if structural_risk<=0: return None
    target=entry*(1-3*risk/1e4)
    best=entry; trail_active=False; trail=np.inf
    end=min(start_i+HORIZON,len(sec)-1)
    exit_i=None; exit_reason="right_censored"; exit_px=None
    mfe=0.; mae=0.
    for j in range(start_i+1,end+1):
        ask=mid[j]*(1+spread[j]/20000)
        favourable=(entry-ask)/entry*1e4
        adverse=(entry-ask)/entry*1e4
        mfe=max(mfe,favourable); mae=min(mae,adverse)
        best=min(best,ask)
        if favourable>=risk: trail_active=True
        if trail_active:
            trail=best*(1+risk/1e4)
        active_stop=min(structural,trail) if trail_active else structural
        hit_stop=ask>=active_stop
        hit_target=ask<=target
        if hit_stop and hit_target:
            exit_i=j; exit_reason="same_second_ambiguous_stop_assumed"; exit_px=active_stop; break
        if hit_stop:
            exit_i=j; exit_reason="trail_stop" if trail_active and trail<structural else "structural_stop"; exit_px=active_stop; break
        if hit_target:
            exit_i=j; exit_reason="target_3R"; exit_px=target; break
    if exit_i is None:
        exit_i=end; exit_px=mid[end]+spread[end]/2
    gross=(entry-exit_px)/entry*1e4
    spread_cost=spread[start_i]/2+spread[exit_i]/2
    slip_cost=2*slip_bps_side
    fee_cost=2*FEE_BPS_SIDE
    net=gross-spread_cost-slip_cost-fee_cost
    return dict(entry_sec=int(sec[start_i]),exit_sec=int(sec[exit_i]),entry_bid=entry,exit_ask=exit_px,
      initial_risk_bps=risk,structural_risk_bps=structural_risk,target_price=target,
      exit_reason=exit_reason,holding_seconds=int(sec[exit_i]-sec[start_i]),
      mfe_bps=mfe,mae_bps=mae,mfe_R=mfe/risk,mae_R=mae/risk,
      gross_bps=gross,spread_cost_bps=spread_cost,fee_bps=fee_cost,slippage_bps=slip_cost,
      net_bps=net,censored=exit_reason=="right_censored")


def main():
    q3=list(Path("q3-source").rglob("q3_joined.parquet"))
    evfiles=list(Path("events-source").rglob("opportunity_catalogue.csv"))
    flowfiles=list(Path("exp0049-source").rglob("source0.parquet"))
    if not (len(q3)==len(evfiles)==len(flowfiles)==1):
        raise RuntimeError(f"Expected one Q3 panel, catalogue and source0 parquet; got {len(q3)}, {len(evfiles)}, {len(flowfiles)}")
    con=duckdb.connect(); con.execute("SET memory_limit='6GB'"); con.execute("SET threads=2")
    q=str(q3[0].resolve()).replace("'","''"); f=str(flowfiles[0].resolve()).replace("'","''")
    d=con.execute(f"""SELECT b.sec::BIGINT sec,b.mid::DOUBLE mid,b.spread_bps::DOUBLE spread,
      b.bid_depth_10::DOUBLE bid10,b.ask_depth_10::DOUBLE ask10,
      coalesce(t.buy0,0)::DOUBLE buy0,coalesce(t.sell0,0)::DOUBLE sell0
      FROM read_parquet('{q}') b LEFT JOIN read_parquet('{f}') t USING(sec)
      WHERE b.mid>0 ORDER BY b.sec""").fetchdf()
    con.close(); d=d.drop_duplicates("sec").sort_values("sec").reset_index(drop=True)
    sec=d.sec.to_numpy(np.int64); mid=d.mid.to_numpy(float); spr=d.spread.to_numpy(float)
    flow=d.sell0.to_numpy(float)-d.buy0.to_numpy(float)
    # 5m realized volatility from completed prior 5m only.
    vol=np.full(len(sec),np.nan); lp=np.log(mid)
    for i in range(1,len(sec)):
        j=nearest(sec,sec[i]-300)
        if j<i and sec[j]-(sec[i]-300)<=2 and i-j>=30:
            vol[i]=np.std(np.diff(lp[j:i+1]),ddof=1)*1e4
    cat=pd.read_csv(evfiles[0])
    cat=cat[cat.family.eq("12bar_range_breakdown")].copy()
    cat=cat.sort_values("signal_close_sec")
    chosen=[]; last=-10**18
    for r in cat.itertuples():
        t=int(r.signal_close_sec)
        if t-last>=10800:
            chosen.append(r); last=t
    candidate=[]; rejected=[]
    for e in chosen:
        t0=int(e.signal_close_sec); decision=t0+30; i=nearest(sec,decision)
        if i>=len(sec) or abs(int(sec[i])-decision)>2 or i<301 or not np.isfinite(vol[i]):
            rejected.append(dict(event_id=str(e.signal_bar_start),reason="missing_decision_or_context")); continue
        if sec[i]-decision>2 or mid[i]>=float(e.reference_level):
            rejected.append(dict(event_id=str(e.signal_bar_start),reason="reference_not_accepted_at_30s")); continue
        # Sum all source-0 sell minus buy prints in the confirmation interval.
        a=nearest(sec,t0+1); b=nearest(sec,t0+30)
        if b>=len(sec) or sec[b]-(t0+30)>2 or a>b:
            rejected.append(dict(event_id=str(e.signal_bar_start),reason="incomplete_flow_window")); continue
        sell_flow=float(flow[a:b+1].sum())
        if sell_flow<=0:
            rejected.append(dict(event_id=str(e.signal_bar_start),reason="sell_flow_not_persistent")); continue
        # Structural invalidation is reference reclaim plus max(2 ticks, 2 spreads).
        entry=mid[i]*(1-spr[i]/20000)
        buffer=max(2*TICK,2*spr[i]/1e4*mid[i])
        stop=float(e.reference_level)+buffer
        risk=(stop-entry)/entry*1e4
        if risk<=0 or risk>100:
            rejected.append(dict(event_id=str(e.signal_bar_start),reason="risk_outside_preregistered_0_100bps",risk_bps=risk)); continue
        result=replay(sec,mid,spr,i,risk,float(e.reference_level))
        if result is None:
            rejected.append(dict(event_id=str(e.signal_bar_start),reason="replay_invalid")); continue
        ts=pd.to_datetime(int(sec[i]),unit="s",utc=True)
        pre=nearest(sec,int(sec[i])-30)
        preflow=float(flow[pre:i].sum())
        prereturn=float(np.log(mid[i-1]/mid[max(0,pre)])*-1e4)
        candidate.append(dict(event_id=str(e.signal_bar_start),signal_sec=t0,decision_sec=int(sec[i]),
          date=ts.strftime("%Y-%m-%d"),tod=ts.hour*60+ts.minute,vol5=float(vol[i]),
          vol_q=np.nan,confirmation_sell_flow=sell_flow,predecision_flow=preflow,
          predecision_return_bps=prereturn,spread_pre_bps=float(spr[i]),reference=float(e.reference_level),
          **result))
    ev=pd.DataFrame(candidate)
    if ev.empty: raise RuntimeError("No candidate signals survived frozen confirmation; inspect rejected_signals.csv")
    # Date-specific quintiles from the completed 5m volatility at valid 5m control timestamps.
    grid=[]
    for t in range(((int(sec[0])+299)//300)*300,int(sec[-1])-HORIZON,300):
        i=nearest(sec,t)
        if i>=len(sec) or abs(sec[i]-t)>2 or i<301 or not np.isfinite(vol[i]): continue
        z=pd.to_datetime(int(sec[i]),unit="s",utc=True)
        grid.append(dict(sec=int(sec[i]),i=i,date=z.strftime("%Y-%m-%d"),tod=z.hour*60+z.minute,vol5=float(vol[i])))
    controls=pd.DataFrame(grid)
    controls["vol_q"]=controls.groupby("date").vol5.transform(
      lambda x:pd.qcut(x.rank(method="first"),5,labels=False,duplicates="drop"))
    ev["vol_q"]=ev.apply(lambda r:int(controls[controls.date.eq(r.date)].iloc[
      (controls.loc[controls.date.eq(r.date),"vol5"]-r.vol5).abs().argmin()].vol_q),axis=1)
    # Exclude candidate decision windows and any original breakdown event windows.
    original_times=np.sort(cat.signal_close_sec.to_numpy(np.int64)+30)
    used=[]; pairrows=[]; ctrlrows=[]
    controls["preflow"]=np.nan; controls["prereturn"]=np.nan; controls["spread"]=np.nan
    for k,r in controls.iterrows():
        i=int(r.i); a=nearest(sec,int(r.sec)-30)
        if a>=i or sec[a]-(int(r.sec)-30)>2: continue
        controls.loc[k,"preflow"]=float(flow[a:i].sum())
        controls.loc[k,"prereturn"]=float(np.log(mid[i-1]/mid[a])*-1e4)
        controls.loc[k,"spread"]=float(spr[i])
    controls=controls.dropna(subset=["preflow","prereturn","spread"]).copy()
    scales={k:max(float(controls[k].std()),1e-6) for k in ["preflow","prereturn","spread"]}
    for e in ev.itertuples():
        pool=controls[(controls.date==e.date)&(controls.vol_q==e.vol_q)&((controls.tod-e.tod).abs()<=120)].copy()
        times=pool.sec.to_numpy(np.int64)
        pos=np.searchsorted(original_times,times)
        near=np.zeros(len(times),dtype=bool)
        valid=pos<len(original_times)
        near[valid]|=(original_times[pos[valid]]<=times[valid]+HORIZON)
        prev=np.maximum(pos-1,0)
        near|=(np.abs(times-original_times[prev])<HORIZON)
        pool=pool.loc[~near]
        pool=pool[~pool.sec.map(lambda x:any(abs(int(x)-u)<3600 for u in used))]
        if pool.empty: continue
        dist=((pool.preflow-e.predecision_flow)/scales["preflow"])**2
        dist+=((pool.prereturn-e.predecision_return_bps)/scales["prereturn"])**2
        dist+=((pool.spread-e.spread_pre_bps)/scales["spread"])**2
        pool=pool.assign(match_distance=dist).nsmallest(2,"match_distance")
        vals=[]
        for c in pool.itertuples():
            ci=int(c.i)
            # Control uses same risk and frozen 3R / 1R trail, no structural reference.
            co=replay(sec,mid,spr,ci,float(e.initial_risk_bps),None)
            if co is None: continue
            used.append(int(c.sec)); vals.append(co)
            ctrlrows.append(dict(event_id=e.event_id,control_sec=int(c.sec),date=e.date,
              match_distance=float(c.match_distance),**co))
        if vals:
            pairrows.append(dict(event_id=e.event_id,date=e.date,event_net_bps=e.net_bps,
              control_net_bps=float(np.mean([v["net_bps"] for v in vals])),
              diff_bps=float(e.net_bps-np.mean([v["net_bps"] for v in vals])),
              n_controls=len(vals),event_exit=e.exit_reason))
    pairs=pd.DataFrame(pairrows); ctrl=pd.DataFrame(ctrlrows)
    # Re-run the exact frozen candidate/control timestamps at each preregistered
    # slippage assumption. Quote prices are reconstructed from spread_bps.
    cost_rows=[]
    for slip_side in (0.0,1.0,2.0):
        cand=[]
        for e in ev.itertuples():
            ii=nearest(sec,int(e.decision_sec))
            rr=replay(sec,mid,spr,ii,float(e.initial_risk_bps),float(e.reference),slip_bps_side=slip_side)
            if rr is not None:
                cand.append(dict(event_id=e.event_id,date=e.date,net_bps=rr["net_bps"]))
        cdf=pd.DataFrame(cand)
        if len(cdf):
            m,lo,hi,p,nd=cluster_mean_ci(cdf,"net_bps")
            cost_rows.append(dict(slippage_bps_per_side=slip_side,candidate_n=len(cdf),
              candidate_mean_net_bps=m,candidate_ci_low=lo,candidate_ci_high=hi,
              candidate_bootstrap_p=p,days=nd))
        if len(ctrl):
            cc=[]
            for c in ctrl.itertuples():
                ci=nearest(sec,int(c.control_sec))
                rr=replay(sec,mid,spr,ci,float(c.initial_risk_bps),None,slip_bps_side=slip_side)
                if rr is not None: cc.append(dict(event_id=c.event_id,date=c.date,net_bps=rr["net_bps"]))
            cctrl=pd.DataFrame(cc)
            if len(cdf) and len(cctrl):
                cm=cctrl.groupby("event_id").net_bps.mean().rename("control_net")
                em=cdf.set_index("event_id").join(cm,how="inner").reset_index()
                em["diff_bps"]=em.net_bps-em.control_net
                dm,dlo,dhi,dp,dd=cluster_mean_ci(em,"diff_bps")
                cost_rows[-1].update(paired_n=len(em),paired_diff_mean_bps=dm,
                  paired_diff_ci_low=dlo,paired_diff_ci_high=dhi,paired_diff_bootstrap_p=dp)
    cost_sensitivity=pd.DataFrame(cost_rows)
    cost_sensitivity.to_csv(OUT/"cost_sensitivity.csv",index=False)
    ev.to_csv(OUT/"candidate_trade_ledger.csv",index=False)
    pd.DataFrame(rejected).to_csv(OUT/"rejected_signals.csv",index=False)
    ctrl.to_csv(OUT/"matched_controls.csv",index=False)
    pairs.to_csv(OUT/"paired_comparisons.csv",index=False)
    if len(pairs):
        mean,lo,hi,p,days=cluster_mean_ci(pairs,"diff_bps")
        comparison=dict(n_pairs=len(pairs),n_days=days,mean_event_minus_control_net_bps=mean,
          ci_low=lo,ci_high=hi,p_bootstrap=p)
    else: comparison=dict(n_pairs=0)
    # Day-cluster CI for candidate standalone net expectancy.
    standalone=cluster_mean_ci(ev,"net_bps")
    summary=dict(experiment="EXP-0051",panel_seconds=len(d),candidate_signals=len(ev),
      original_deoverlapped_breakdowns=len(chosen),rejected_signals=len(rejected),
      rejection_reasons=pd.DataFrame(rejected).reason.value_counts().to_dict() if rejected else {},
      matched_pairs=len(pairs),matched_controls=len(ctrl),coverage_fraction=float(len(ev)/len(chosen)) if chosen else 0,
      standalone_net_mean_bps=standalone[0],standalone_net_ci_low=standalone[1],
      standalone_net_ci_high=standalone[2],standalone_net_bootstrap_p=standalone[3],
      standalone_days=standalone[4],paired_comparison=comparison,
      exit_reason_counts=ev.exit_reason.value_counts().to_dict(),
      target_first_rate=float((ev.exit_reason=="target_3R").mean()),
      structural_stop_rate=float((ev.exit_reason=="structural_stop").mean()),
      trail_stop_rate=float((ev.exit_reason=="trail_stop").mean()),
      censored_rate=float(ev.censored.mean()),\n      cost_sensitivity=cost_rows,
      median_holding_seconds=float(ev.holding_seconds.median()),
      median_mfe_bps=float(ev.mfe_bps.median()),median_mae_bps=float(ev.mae_bps.median()),
      quote_method="reconstructed bid/ask = midpoint * (1 +/- spread_bps/20000); not exchange fills",
      costs="1bp/side fee + 1bp/side primary slippage; 0/1/2bps per-side slippage sensitivity also reported; spread crossed on entry and exit",
      exit_rule="structural reclaim + max(2 ticks,2 spreads); +3R target; 1R trailing giveback activates after +1R; 3h right censor",
      limitations=["No queue position, latency, market impact or partial-fill model.",
       "Controls use the same risk and generic 3R/1R trailing exit, not a structurally identical reference stop.",
       "Controls are observational matched periods, not causal counterfactuals.",
       "Source-0 flow is aggregate public prints and cannot identify participants or intent.",
       "No OI/positioning join in this experiment."])
    (OUT/"summary.json").write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2))
    print("\nCANDIDATE OUTCOMES\n",ev.groupby("exit_reason").agg(n=("event_id","size"),mean_net=("net_bps","mean"),median_net=("net_bps","median")).to_string())


if __name__=="__main__":
    main()

