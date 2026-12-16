#!/usr/bin/env python3
"""EXP-0025B: event-aware one-second replay of prior-low sweep/reclaim longs."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

EVENTS=Path("input/behavioural_event_episodes.csv")
PROFILES=Path("input/volume_profile_features.csv")
SOURCE=Path("input/q3_joined.parquet")
OUT=Path("research-output/exp0025b-sweep-reclaim-dynamic-exits")
OUT.mkdir(parents=True,exist_ok=True)
MAX_HOLD_SEC=180*60
MAX_ENTRY_DELAY_SEC=5
EXTRA_ROUND_TRIP_STRESS_BPS=2.0
FEE_PER_SIDE=(0.0,1.0,2.0)

CONFIGS=[
 {"name":"structural_025ATR_to_1hPOC","buffer_atr":0.25,"target":"vp_1h_normal_poc_price","exit":"structural"},
 {"name":"structural_050ATR_to_1hPOC","buffer_atr":0.50,"target":"vp_1h_normal_poc_price","exit":"structural"},
 {"name":"structural_100ATR_to_1hPOC","buffer_atr":1.00,"target":"vp_1h_normal_poc_price","exit":"structural"},
 {"name":"structural_050ATR_to_1hVAH","buffer_atr":0.50,"target":"vp_1h_normal_vah_price","exit":"structural"},
 {"name":"reclaim_loss_3sec_to_1hPOC","buffer_atr":0.50,"target":"vp_1h_normal_poc_price","exit":"reclaim"},
 {"name":"trail_after_1R_050ATR","buffer_atr":0.50,"target":None,"exit":"trail"},
 {"name":"structural_050ATR_to_4hPOC","buffer_atr":0.50,"target":"vp_4h_normal_poc_price","exit":"structural"},
]

def metrics(g,fee):
    net=g.gross_net_bps-EXTRA_ROUND_TRIP_STRESS_BPS-2*fee
    wins=net[net>0]; losses=net[net<0]
    cum=net.cumsum().to_numpy()
    peak=np.maximum.accumulate(np.r_[0.0,cum])[1:]
    dd=peak-cum
    gp=float(wins.sum()); gl=float(-losses.sum())
    return {
      "trades":len(g),"active_days":int(g.decision_date.nunique()),
      "mean_net_bps":float(net.mean()),"median_net_bps":float(net.median()),
      "win_rate_pct":float((net>0).mean()*100),
      "average_win_bps":float(wins.mean()) if len(wins) else None,
      "average_loss_bps":float(losses.mean()) if len(losses) else None,
      "average_win_to_abs_loss":float(wins.mean()/abs(losses.mean())) if len(wins) and len(losses) else None,
      "profit_factor":gp/gl if gl else None,
      "p10_net_bps":float(net.quantile(.10)),"p90_net_bps":float(net.quantile(.90)),
      "max_drawdown_bps":float(dd.max()) if len(dd) else None,
      "mean_R":float((net/g.initial_risk_bps).mean()),
      "median_R":float((net/g.initial_risk_bps).median()),
      "median_MFE_bps":float(g.mfe_mid_bps.median()),
      "median_MAE_bps":float(g.mae_mid_bps.median()),
      "median_hold_minutes":float(g.hold_seconds.median()/60),
      "fee_per_side_bps":fee,
    }

def run_config(events,sec,mid,spread,cfg):
    rows=[]; skipped={"overlap":0,"entry_delay":0,"no_path":0,"no_target_above_entry":0,"invalid_risk":0}
    next_free=-1
    for r in events.sort_values("trigger_close_ms").itertuples(index=False):
        decision_sec=int(r.trigger_close_ms//1000)
        if decision_sec<next_free:
            skipped["overlap"]+=1; continue
        ei=int(np.searchsorted(sec,decision_sec,side="right"))
        if ei>=len(sec): skipped["no_path"]+=1; continue
        delay=int(sec[ei]-decision_sec)
        if delay<1 or delay>MAX_ENTRY_DELAY_SEC:
            skipped["entry_delay"]+=1; continue
        if not np.isfinite(mid[ei]) or not np.isfinite(spread[ei]): continue
        entry_mid=float(mid[ei]); entry_spread=float(spread[ei])
        entry_ask=entry_mid*(1+entry_spread/20000)
        atr=float(r.atr_14_bps)
        if not np.isfinite(atr) or atr<=0: skipped["invalid_risk"]+=1; continue
        buffer_bps=max(1.0,atr*cfg["buffer_atr"])
        # The sweep low is the structural failure point; the volatility buffer is
        # frozen from the completed trigger candle, not recalculated with future data.
        stop_price=float(r.low)*(1-buffer_bps/10000)
        initial_risk=(entry_ask-stop_price)/entry_ask*10000
        if not np.isfinite(initial_risk) or initial_risk<=0:
            skipped["invalid_risk"]+=1; continue
        target_price=None
        if cfg["target"]:
            target_price=float(getattr(r,cfg["target"]))
            if not np.isfinite(target_price) or target_price<=entry_ask:
                skipped["no_target_above_entry"]+=1; continue
        end_sec=int(sec[ei]+MAX_HOLD_SEC)
        end_idx=int(np.searchsorted(sec,end_sec,side="left"))
        if end_idx>=len(sec):
            skipped["no_path"]+=1; continue
        ix=np.arange(ei,end_idx+1)
        mids=mid[ix]; spr=spread[ix]
        bids=mids*(1-spr/20000)
        exit_idx=end_idx; reason="max_hold"; trigger_gap=0
        highwater=-np.inf; below_ref_count=0; trail_active=False; trail_price=stop_price
        for j in range(len(ix)):
            bid=float(bids[j])
            if not np.isfinite(bid): continue
            prev_sec=int(sec[ix[j-1]]) if j>0 else int(sec[ei])
            cur_sec=int(sec[ix[j]])
            gap=cur_sec-prev_sec if j>0 else 0
            if bid>highwater: highwater=bid
            # Structural stop is always active.
            stop_hit=bid<=stop_price
            # Behavioural invalidation: three consecutive observed seconds below
            # the reclaimed reference; isolated flickers do not trigger.
            below_ref_count=below_ref_count+1 if bid<float(r.reference_price) else 0
            reclaim_hit=(cfg["exit"]=="reclaim" and below_ref_count>=3)
            # Causal trailing protection: activate at +1R, then trail high-water
            # by 0.5R, never loosen the original stop.
            if cfg["exit"]=="trail":
                if bid>=entry_ask+initial_risk/10000*entry_ask:
                    trail_active=True
                if trail_active:
                    trail_price=max(stop_price,entry_ask,highwater-initial_risk*0.5/10000*entry_ask)
            trail_hit=(cfg["exit"]=="trail" and trail_active and bid<=trail_price)
            target_hit=(target_price is not None and bid>=target_price)
            if stop_hit or reclaim_hit or trail_hit:
                exit_idx=int(ix[j]); trigger_gap=gap
                reason="structural_stop" if stop_hit else ("reclaim_lost" if reclaim_hit else "trailing_stop")
                break
            if target_hit:
                exit_idx=int(ix[j]); trigger_gap=gap; reason="profile_target"; break
        exit_mid=float(mid[exit_idx]); exit_spread=float(spread[exit_idx])
        exit_bid=exit_mid*(1-exit_spread/20000)
        gross=(exit_bid/entry_ask-1)*10000
        path_mid=mid[ei:exit_idx+1]
        path_sec=sec[ei:exit_idx+1]
        gaps=np.diff(path_sec)
        max_gap=int(gaps.max()) if len(gaps) else 0
        expected=int(path_sec[-1]-path_sec[0]+1)
        coverage=float(len(path_sec)/expected*100) if expected>0 else None
        mfe=float((np.nanmax(path_mid)/entry_mid-1)*10000)
        mae=float((np.nanmin(path_mid)/entry_mid-1)*10000)
        rows.append({
          "config":cfg["name"],"event_id":r.episode_id,"reference":r.reference,"coincident_references":r.coincident_references,
          "decision_ms":int(r.trigger_close_ms),
          "decision_date":pd.to_datetime(r.trigger_close_ms,unit="ms",utc=True).strftime("%Y-%m-%d"),
          "entry_sec":int(sec[ei]),"exit_sec":int(sec[exit_idx]),"entry_delay_sec":delay,
          "hold_seconds":int(sec[exit_idx]-sec[ei]),"exit_reason":reason,
          "entry_mid":entry_mid,"entry_ask":entry_ask,"exit_mid":exit_mid,"exit_bid":exit_bid,
          "entry_spread_bps":entry_spread,"exit_spread_bps":exit_spread,
          "reference_price":float(r.reference_price),"sweep_low":float(r.low),
          "structural_stop_price":stop_price,"buffer_bps":buffer_bps,
          "initial_risk_bps":initial_risk,"target_price":target_price,
          "target_distance_bps":((target_price/entry_ask-1)*10000) if target_price else None,
          "gross_net_bps":gross,"mfe_mid_bps":mfe,"mae_mid_bps":mae,
          "net_R_before_fees":gross/initial_risk,
          "max_path_gap_sec":max_gap,"path_gaps_gt1s":int((gaps>1).sum()),
          "path_gaps_gt2s":int((gaps>2).sum()),"path_gaps_gt5s":int((gaps>5).sum()),
          "path_coverage_pct":coverage,"exit_trigger_gap_sec":trigger_gap,
        })
        next_free=int(sec[exit_idx])
    return pd.DataFrame(rows),skipped

def main():
    events=pd.read_csv(EVENTS).rename(columns={"5m_atr_14_bps":"atr_14_bps"})
    profiles=pd.read_csv(PROFILES)
    source=pd.read_parquet(SOURCE,columns=["sec","mid","spread_bps"])
    events["trigger_close_ms"]=events.trigger_close_ms.astype("int64")
    profiles["close_ms"]=profiles.close_ms.astype("int64")
    ev=events[events.event_family.eq("sweep_reclaim_low")].merge(
        profiles,left_on="trigger_close_ms",right_on="close_ms",how="left",validate="many_to_one")
    ev=ev[ev.reference.isin(["prior_4h_low","prior_utc_session_low","prior_24h_low"])].copy()
    raw_event_count=len(ev)
    # One completed candle can sweep multiple reference lows. Treat simultaneous
    # labels as ONE market episode; prefer the broadest reference and retain all labels.
    priority={"prior_24h_low":0,"prior_utc_session_low":1,"prior_4h_low":2}
    ev["_ref_priority"]=ev.reference.map(priority)
    coincident=ev.groupby("trigger_close_ms").reference.agg(
        lambda x:";".join(sorted(set(x),key=lambda v:priority[v]))).rename("coincident_references")
    ev=ev.sort_values(["trigger_close_ms","_ref_priority"]).drop_duplicates("trigger_close_ms",keep="first")
    ev=ev.merge(coincident,on="trigger_close_ms",how="left",validate="one_to_one")
    ev=ev.drop(columns=["_ref_priority"])
    source=source.dropna(subset=["sec","mid","spread_bps"]).sort_values("sec").drop_duplicates("sec").reset_index(drop=True)
    sec=source.sec.to_numpy(np.int64); mid=source.mid.to_numpy(float); spread=source.spread_bps.to_numpy(float)
    if len(ev)==0 or len(sec)<100000: raise RuntimeError("Insufficient event or one-second source rows")
    ledgers=[]; skip_rows=[]
    for cfg in CONFIGS:
        ledger,skipped=run_config(ev,sec,mid,spread,cfg)
        if len(ledger):
            ledger["split"]=np.where(ledger.decision_ms<pd.Timestamp("2026-10-21",tz="UTC").value//1_000_000,
                                     "development_oct01_20","later_period_previously_inspected_oct21_31")
            ledgers.append(ledger)
        skip_rows.append({"config":cfg["name"],**skipped,"completed_trades":len(ledger)})
    if not ledgers: raise RuntimeError("No event trades completed")
    trades=pd.concat(ledgers,ignore_index=True)
    trades.to_csv(OUT/"trade_ledger.csv",index=False)
    pd.DataFrame(skip_rows).to_csv(OUT/"skipped_event_audit.csv",index=False)
    summaries=[]
    for (config,split),g in trades.groupby(["config","split"]):
        for fee in FEE_PER_SIDE:
            summaries.append({"config":config,"split":split,**metrics(g,fee)})
    pd.DataFrame(summaries).to_csv(OUT/"replay_summary.csv",index=False)
    refrows=[]
    for (config,split,ref),g in trades.groupby(["config","split","reference"]):
        net=g.gross_net_bps-EXTRA_ROUND_TRIP_STRESS_BPS-2.0
        refrows.append({"config":config,"split":split,"reference":ref,"n":len(g),
            "mean_net_2bps_side_fee":net.mean(),"median_net_2bps_side_fee":net.median(),
            "win_rate_pct_2bps_side_fee":(net>0).mean()*100,
            "median_initial_risk_bps":g.initial_risk_bps.median(),
            "median_hold_minutes":g.hold_seconds.median()/60})
    pd.DataFrame(refrows).to_csv(OUT/"reference_breakdown.csv",index=False)
    gap=[]
    for (config,split),g in trades.groupby(["config","split"]):
        gap.append({"config":config,"split":split,"trades":len(g),
            "trades_with_gap_gt1s":int((g.path_gaps_gt1s>0).sum()),
            "trades_with_gap_gt2s":int((g.path_gaps_gt2s>0).sum()),
            "trades_with_gap_gt5s":int((g.path_gaps_gt5s>0).sum()),
            "max_path_gap_sec":int(g.max_path_gap_sec.max()),
            "median_path_coverage_pct":float(g.path_coverage_pct.median()),
            "triggers_after_gap_gt1s":int((g.exit_trigger_gap_sec>1).sum())})
    pd.DataFrame(gap).to_csv(OUT/"path_gap_audit.csv",index=False)
    meta={
      "experiment":"EXP-0025B prior-low sweep/reclaim one-second dynamic exit replay",
      "events":"Frozen EXP-0024A sweep_reclaim_low episodes; simultaneous triggers at one 5m close are merged, preferring 24h then session then 4h reference; all coincident references retained.",
      "entry":"First observed one-second snapshot strictly after completed 5m reclaim close; buy at estimated ask; maximum delay 5s",
      "initial_invalidation":"Trigger-candle sweep low minus a buffer frozen from trigger 5m ATR(14): 0.25/0.50/1.00 ATR",
      "behavioural_invalidation":"For one configuration, three consecutive observed one-second bids below the reclaimed reference",
      "trailing":"For one configuration, activate at +1R then trail high-water bid by 0.5R; never loosen initial structural stop",
      "profit_objectives":"Entry-time normal-trade 1h POC, 1h VAH or 4h POC when above entry; no target for trailing-only configuration",
      "max_holding":"180 minutes is a hard safety cap only, not the strategy exit rule",
      "execution":"Marketable long entry at ask and exit at bid from sampled one-second book snapshots; no queue/partial fill guarantee",
      "costs":"Observed spread crossing +2bps extra round-trip stress + 0/1/2bps per-side fee sensitivities; funding excluded",
      "replay":"One position at a time per configuration; event triggers arriving before prior exit are skipped",
      "path":"One-second sampled midpoint/spread; path gaps and trigger gaps reported; MFE/MAE are diagnostics",
      "split":"Oct1-20 development; Oct21-31 previously inspected diagnostic replication, not pristine validation",
      "limitations":"One venue, one month, no actual queue, exact partial fills, liquidation feed or validated funding cashflows. No strategy promotion."
    }
    (OUT/"metadata.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps({"raw_event_labels":raw_event_count,"deduplicated_event_episodes":len(ev),"source_snapshots":len(source),"trades":len(trades),
       "configs":trades.config.value_counts().to_dict(),"skipped":skip_rows},indent=2),flush=True)

if __name__=="__main__": main()
