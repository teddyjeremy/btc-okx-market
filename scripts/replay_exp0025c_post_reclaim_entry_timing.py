#!/usr/bin/env python3
"""EXP-0025C: test post-reclaim entry acceptance and retest timing."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

EVENTS=Path("input/behavioural_event_episodes.csv")
PROFILES=Path("input/volume_profile_features.csv")
SOURCE=Path("input/q3_joined.parquet")
OUT=Path("research-output/exp0025c-post-reclaim-entry-timing")
OUT.mkdir(parents=True,exist_ok=True)
MAX_ENTRY_WAIT_SEC=10*60
MAX_HOLD_SEC=180*60
EXTRA_ROUND_TRIP_STRESS_BPS=2.0
FEE_PER_SIDE=(0.0,1.0,2.0)
CONFIGS=[
 {"name":"immediate_baseline","entry":"immediate"},
 {"name":"accept_30s_above_1bp","entry":"accept"},
 {"name":"retest_0to3bp_then_bounce_5bp","entry":"retest"},
]

def find_entry(start_idx,deadline,sec,bids,reference,mode):
    below=0; accepted=0; retested=False
    for j in range(start_idx,len(sec)):
        if int(sec[j])>deadline: break
        if j>start_idx and int(sec[j])-int(sec[j-1])>1:
            return None,"gap_during_confirmation"
        bid=float(bids[j])
        if not np.isfinite(bid): continue
        below=below+1 if bid<reference else 0
        if below>=3:
            return None,"invalidated_below_reclaim"
        if mode=="immediate":
            return j,"immediate"
        if mode=="accept":
            accepted=accepted+1 if bid>=reference*1.0001 else 0
            if accepted>=30:
                return j,"30s_acceptance"
        elif mode=="retest":
            if not retested and reference<=bid<=reference*1.0003:
                retested=True
            if retested and bid>=reference*1.0005:
                return j,"retest_then_bounce"
    if mode=="retest" and retested:
        return None,"retest_no_bounce_within_wait"
    return None,"no_confirmation_within_wait"

def summarize(g,fee):
    net=g.gross_net_bps-EXTRA_ROUND_TRIP_STRESS_BPS-2*fee
    w=net[net>0]; l=net[net<0]
    gp=float(w.sum()); gl=float(-l.sum())
    return {
      "trades":len(g),"active_days":int(g.decision_date.nunique()),
      "mean_net_bps":float(net.mean()),"median_net_bps":float(net.median()),
      "win_rate_pct":float((net>0).mean()*100),
      "average_win_bps":float(w.mean()) if len(w) else None,
      "average_loss_bps":float(l.mean()) if len(l) else None,
      "average_win_to_abs_loss":float(w.mean()/abs(l.mean())) if len(w) and len(l) else None,
      "profit_factor":gp/gl if gl else None,
      "p10_net_bps":float(net.quantile(.10)),
      "mean_R":float((net/g.initial_risk_bps).mean()),
      "median_R":float((net/g.initial_risk_bps).median()),
      "median_entry_delay_sec":float(g.entry_delay_sec.median()),
      "median_entry_distance_from_reference_bps":float(g.entry_distance_from_reference_bps.median()),
      "median_initial_risk_bps":float(g.initial_risk_bps.median()),
      "median_target_distance_bps":float(g.target_distance_bps.median()),
      "median_hold_minutes":float(g.hold_seconds.median()/60),
      "fee_per_side_bps":fee,
    }

def replay(events,sec,mid,spread,cfg):
    ledger=[]; skips={"overlap":0,"entry_confirmation":0,"invalidated":0,"confirmation_gap":0,
                      "target_not_above_entry":0,"invalid_risk":0,"no_path":0}
    next_free=-1
    bids_all=mid*(1-spread/20000)
    for r in events.sort_values("trigger_close_ms").itertuples(index=False):
        decision=int(r.trigger_close_ms//1000)
        if decision<next_free:
            skips["overlap"]+=1; continue
        start=int(np.searchsorted(sec,decision,side="right"))
        if start>=len(sec):
            skips["no_path"]+=1; continue
        entry_idx,entry_reason=find_entry(start,decision+MAX_ENTRY_WAIT_SEC,sec,bids_all,
                                           float(r.reference_price),cfg["entry"])
        if entry_idx is None:
            if entry_reason=="invalidated_below_reclaim": skips["invalidated"]+=1
            elif entry_reason=="gap_during_confirmation": skips["confirmation_gap"]+=1
            else: skips["entry_confirmation"]+=1
            continue
        delay=int(sec[entry_idx]-decision)
        if delay<1 or delay>MAX_ENTRY_WAIT_SEC:
            skips["entry_confirmation"]+=1; continue
        em=float(mid[entry_idx]); es=float(spread[entry_idx])
        entry_ask=em*(1+es/20000)
        atr=float(r.atr_14_bps)
        if not np.isfinite(atr) or atr<=0:
            skips["invalid_risk"]+=1; continue
        buffer_bps=max(1.0,atr*.50)
        stop=float(r.low)*(1-buffer_bps/10000)
        risk=(entry_ask-stop)/entry_ask*10000
        if not np.isfinite(risk) or risk<=0:
            skips["invalid_risk"]+=1; continue
        target=float(r.vp_1h_normal_poc_price)
        if not np.isfinite(target) or target<=entry_ask:
            skips["target_not_above_entry"]+=1; continue
        end_sec=int(sec[entry_idx]+MAX_HOLD_SEC)
        end_idx=int(np.searchsorted(sec,end_sec,side="left"))
        if end_idx>=len(sec):
            skips["no_path"]+=1; continue
        exit_idx=end_idx; reason="max_hold"; trigger_gap=0
        for j in range(entry_idx,end_idx+1):
            bid=float(bids_all[j])
            if not np.isfinite(bid): continue
            if bid<=stop:
                exit_idx=j; reason="structural_stop"
                trigger_gap=int(sec[j]-sec[j-1]) if j>entry_idx else 0
                break
            if bid>=target:
                exit_idx=j; reason="1h_POC_target"
                trigger_gap=int(sec[j]-sec[j-1]) if j>entry_idx else 0
                break
        xm=float(mid[exit_idx]); xs=float(spread[exit_idx])
        exit_bid=xm*(1-xs/20000)
        gross=(exit_bid/entry_ask-1)*10000
        path=mid[entry_idx:exit_idx+1]
        psec=sec[entry_idx:exit_idx+1]
        gaps=np.diff(psec)
        expected=int(psec[-1]-psec[0]+1)
        ledger.append({
          "config":cfg["name"],"event_id":r.episode_id,"reference":r.reference,
          "coincident_references":r.coincident_references,"entry_reason":entry_reason,
          "decision_ms":int(r.trigger_close_ms),
          "decision_date":pd.to_datetime(r.trigger_close_ms,unit="ms",utc=True).strftime("%Y-%m-%d"),
          "entry_sec":int(sec[entry_idx]),"exit_sec":int(sec[exit_idx]),
          "entry_delay_sec":delay,"hold_seconds":int(sec[exit_idx]-sec[entry_idx]),
          "exit_reason":reason,"entry_mid":em,"entry_ask":entry_ask,
          "exit_mid":xm,"exit_bid":exit_bid,"reference_price":float(r.reference_price),
          "entry_distance_from_reference_bps":(entry_ask/float(r.reference_price)-1)*10000,
          "sweep_low":float(r.low),"stop_price":stop,"buffer_bps":buffer_bps,
          "initial_risk_bps":risk,"target_price":target,
          "target_distance_bps":(target/entry_ask-1)*10000,
          "gross_net_bps":gross,"net_R_before_fees":gross/risk,
          "mfe_mid_bps":(np.nanmax(path)/em-1)*10000,
          "mae_mid_bps":(np.nanmin(path)/em-1)*10000,
          "max_path_gap_sec":int(gaps.max()) if len(gaps) else 0,
          "path_gaps_gt1s":int((gaps>1).sum()),"path_gaps_gt2s":int((gaps>2).sum()),
          "path_gaps_gt5s":int((gaps>5).sum()),
          "path_coverage_pct":len(path)/expected*100 if expected>0 else None,
          "exit_trigger_gap_sec":trigger_gap,
        })
        next_free=int(sec[exit_idx])
    return pd.DataFrame(ledger),skips

def main():
    events=pd.read_csv(EVENTS).rename(columns={"5m_atr_14_bps":"atr_14_bps"})
    profiles=pd.read_csv(PROFILES)
    source=pd.read_parquet(SOURCE,columns=["sec","mid","spread_bps"])
    ev=events[events.event_family.eq("sweep_reclaim_low")].merge(
        profiles,left_on="trigger_close_ms",right_on="close_ms",how="left",validate="many_to_one")
    ev=ev[ev.reference.isin(["prior_4h_low","prior_utc_session_low","prior_24h_low"])].copy()
    raw_labels=len(ev)
    priority={"prior_24h_low":0,"prior_utc_session_low":1,"prior_4h_low":2}
    ev["_priority"]=ev.reference.map(priority)
    coincident=ev.groupby("trigger_close_ms").reference.agg(
        lambda x:";".join(sorted(set(x),key=lambda v:priority[v]))).rename("coincident_references")
    ev=ev.sort_values(["trigger_close_ms","_priority"]).drop_duplicates("trigger_close_ms",keep="first")
    ev=ev.merge(coincident,on="trigger_close_ms",how="left",validate="one_to_one").drop(columns=["_priority"])
    source=source.dropna(subset=["sec","mid","spread_bps"]).sort_values("sec").drop_duplicates("sec").reset_index(drop=True)
    sec=source.sec.to_numpy(np.int64); mid=source.mid.to_numpy(float); spread=source.spread_bps.to_numpy(float)
    outputs=[]; skips=[]
    for cfg in CONFIGS:
        ledger,skipped=replay(ev,sec,mid,spread,cfg)
        if len(ledger):
            ledger["split"]=np.where(ledger.decision_ms<pd.Timestamp("2026-10-21",tz="UTC").value//1_000_000,
                                     "development_oct01_20","later_period_previously_inspected_oct21_31")
            outputs.append(ledger)
        skips.append({"config":cfg["name"],**skipped,"completed_trades":len(ledger)})
    if not outputs: raise RuntimeError("No trades completed")
    trades=pd.concat(outputs,ignore_index=True)
    trades.to_csv(OUT/"trade_ledger.csv",index=False)
    pd.DataFrame(skips).to_csv(OUT/"skipped_event_audit.csv",index=False)
    summaries=[]
    for (config,split),g in trades.groupby(["config","split"]):
        for fee in FEE_PER_SIDE:
            summaries.append({"config":config,"split":split,**summarize(g,fee)})
    pd.DataFrame(summaries).to_csv(OUT/"replay_summary.csv",index=False)
    exits=pd.crosstab([trades.config,trades.split],trades.exit_reason).reset_index()
    exits.to_csv(OUT/"exit_reason_counts.csv",index=False)
    gaps=[]
    for (config,split),g in trades.groupby(["config","split"]):
        gaps.append({"config":config,"split":split,"trades":len(g),
          "trades_with_gap_gt1s":int((g.path_gaps_gt1s>0).sum()),
          "trades_with_gap_gt2s":int((g.path_gaps_gt2s>0).sum()),
          "trades_with_gap_gt5s":int((g.path_gaps_gt5s>0).sum()),
          "max_path_gap_sec":int(g.max_path_gap_sec.max()),
          "median_path_coverage_pct":float(g.path_coverage_pct.median())})
    pd.DataFrame(gaps).to_csv(OUT/"path_gap_audit.csv",index=False)
    meta={
      "experiment":"EXP-0025C post-reclaim entry timing",
      "raw_reference_labels":raw_labels,"deduplicated_market_episodes":len(ev),
      "events":"Frozen prior-low sweep/reclaim cohort; simultaneous same-close reference labels merged, priority 24h > session > 4h",
      "entry_rules":{
        "immediate":"First one-second snapshot after completed 5m reclaim close",
        "acceptance":"30 consecutive one-second bids at least 1bp above reclaimed reference; reset count if threshold fails",
        "retest":"After trigger, observe a bid retest in (reference, reference+3bps], then enter on recovery to at least reference+5bps"
      },
      "entry_wait_max":"10 minutes; three consecutive bids below reference invalidate before entry",
      "exit":"Same 0.50 ATR structural stop below trigger sweep low and entry-time normal-trade 1h POC target as EXP-0025B; no exit parameter changed",
      "execution":"Long entry at estimated ask and exit at estimated bid from sampled one-second midpoint/spread",
      "replay":"One position at a time; 180m hard safety cap; observed spread +2bps round-trip stress; 0/1/2bps per-side fee sensitivities",
      "split":"Oct1-20 development; Oct21-31 previously inspected diagnostic, not untouched holdout",
      "limitations":"One venue/month, sampled quotes not guaranteed fills, no queue/partial fills/funding; no strategy promotion."
    }
    (OUT/"metadata.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps({"raw_reference_labels":raw_labels,"unique_market_episodes":len(ev),
      "source_snapshots":len(source),"trades":len(trades),"skips":skips},indent=2),flush=True)

if __name__=="__main__":main()
