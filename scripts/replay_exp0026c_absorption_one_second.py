#!/usr/bin/env python3
"""EXP-0026C: one-second execution replay of confirmed absorption longs vs controls."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

BOOK=Path("input/q3_joined.parquet")
FEATURES=Path("input/one_minute_absorption_features.csv")
EPISODES=Path("input/deduplicated_setup_episodes.csv")
PROFILES=Path("input/volume_profile_features.csv")
OUT=Path("research-output/exp0026c-absorption-one-second-replay")
OUT.mkdir(parents=True,exist_ok=True)
MAX_HOLD=180*60
EXTRA_STRESS=2.0
FEES=(0.0,1.0,2.0)
CONFIGS=[
 {"name":"0.25range_to_1hPOC","buffer_fraction":0.25,"target":"vp_1h_normal_poc_price","mode":"target"},
 {"name":"0.50range_to_1hPOC","buffer_fraction":0.50,"target":"vp_1h_normal_poc_price","mode":"target"},
 {"name":"0.50range_to_1hVAH","buffer_fraction":0.50,"target":"vp_1h_normal_vah_price","mode":"target"},
 {"name":"trail_after_1R_0.50R","buffer_fraction":0.50,"target":None,"mode":"trail"},
]

def summarize(g,fee):
    net=g.gross_net_bps-EXTRA_STRESS-2*fee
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
      "p10_net_bps":float(net.quantile(.10)),"p90_net_bps":float(net.quantile(.90)),
      "mean_R":float((net/g.initial_risk_bps).mean()),
      "median_R":float((net/g.initial_risk_bps).median()),
      "median_initial_risk_bps":float(g.initial_risk_bps.median()),
      "median_target_distance_bps":float(g.target_distance_bps.median()),
      "median_hold_minutes":float(g.hold_seconds.median()/60),
      "fee_per_side_bps":fee,
    }

def replay_one(events,sec,mid,spread,cfg):
    rows=[]; skipped={"overlap":0,"target_not_above_entry":0,"invalid_risk":0,"no_entry":0,"no_path":0}
    next_free=-1
    for r in events.sort_values("trigger_close_ms").itertuples(index=False):
        decision_sec=int(r.trigger_close_ms//1000)
        if decision_sec<next_free:
            skipped["overlap"]+=1; continue
        ei=int(np.searchsorted(sec,decision_sec,side="right"))
        if ei>=len(sec) or int(sec[ei])-decision_sec>5:
            skipped["no_entry"]+=1; continue
        em=float(mid[ei]); es=float(spread[ei])
        if not np.isfinite(em) or not np.isfinite(es): skipped["no_entry"]+=1; continue
        entry_ask=em*(1+es/20000)
        buffer_bps=max(1.0,float(r.setup_range_bps)*cfg["buffer_fraction"])
        stop=float(r.setup_5m_low)*(1-buffer_bps/10000)
        risk=(entry_ask-stop)/entry_ask*10000
        if not np.isfinite(risk) or risk<=0:
            skipped["invalid_risk"]+=1; continue
        target=None
        if cfg["target"]:
            target=float(getattr(r,cfg["target"]))
            if not np.isfinite(target) or target<=entry_ask:
                skipped["target_not_above_entry"]+=1; continue
        end_sec=int(sec[ei]+MAX_HOLD)
        end_idx=int(np.searchsorted(sec,end_sec,side="left"))
        if end_idx>=len(sec):
            skipped["no_path"]+=1; continue
        exit_idx=end_idx; reason="max_hold"; trigger_gap=0
        highwater=-np.inf; trail_active=False; trail_price=stop
        for j in range(ei,end_idx+1):
            bid=float(mid[j])*(1-float(spread[j])/20000)
            if not np.isfinite(bid): continue
            if bid>highwater: highwater=bid
            stop_hit=bid<=stop
            if cfg["mode"]=="trail":
                if bid>=entry_ask+entry_ask*risk/10000:
                    trail_active=True
                if trail_active:
                    trail_price=max(stop,entry_ask,highwater-entry_ask*risk*0.5/10000)
            trail_hit=cfg["mode"]=="trail" and trail_active and bid<=trail_price
            target_hit=target is not None and bid>=target
            if stop_hit or trail_hit:
                exit_idx=j; reason="structural_stop" if stop_hit else "trailing_stop"
                trigger_gap=int(sec[j]-sec[j-1]) if j>ei else 0
                break
            if target_hit:
                exit_idx=j; reason="profile_target"
                trigger_gap=int(sec[j]-sec[j-1]) if j>ei else 0
                break
        xm=float(mid[exit_idx]); xs=float(spread[exit_idx])
        exit_bid=xm*(1-xs/20000)
        gross=(exit_bid/entry_ask-1)*10000
        path_mid=mid[ei:exit_idx+1]; path_sec=sec[ei:exit_idx+1]
        gaps=np.diff(path_sec); expected=int(path_sec[-1]-path_sec[0]+1)
        rows.append({
          "config":cfg["name"],"cohort":r.cohort,"split":r.split,
          "direction":r.direction,"trigger_close_ms":int(r.trigger_close_ms),
          "decision_date":pd.to_datetime(r.trigger_close_ms,unit="ms",utc=True).strftime("%Y-%m-%d"),
          "entry_sec":int(sec[ei]),"exit_sec":int(sec[exit_idx]),
          "entry_delay_sec":int(sec[ei]-decision_sec),"hold_seconds":int(sec[exit_idx]-sec[ei]),
          "exit_reason":reason,"entry_mid":em,"entry_ask":entry_ask,"exit_mid":xm,"exit_bid":exit_bid,
          "entry_spread_bps":es,"exit_spread_bps":xs,
          "setup_5m_low":float(r.setup_5m_low),"setup_5m_high":float(r.setup_5m_high),
          "setup_range_bps":float(r.setup_range_bps),"buffer_bps":buffer_bps,
          "stop_price":stop,"initial_risk_bps":risk,"target_price":target,
          "target_distance_bps":(target/entry_ask-1)*10000 if target is not None else np.nan,
          "gross_net_bps":gross,"net_R_before_fees":gross/risk,
          "mfe_mid_bps":(np.nanmax(path_mid)/em-1)*10000,
          "mae_mid_bps":(np.nanmin(path_mid)/em-1)*10000,
          "max_path_gap_sec":int(gaps.max()) if len(gaps) else 0,
          "path_gaps_gt1s":int((gaps>1).sum()),"path_gaps_gt2s":int((gaps>2).sum()),
          "path_gaps_gt5s":int((gaps>5).sum()),
          "path_coverage_pct":len(path_mid)/expected*100 if expected>0 else None,
          "exit_trigger_gap_sec":trigger_gap,
        })
        next_free=int(sec[exit_idx])
    return pd.DataFrame(rows),skipped

def main():
    features=pd.read_csv(FEATURES).sort_values("minute_sec").reset_index(drop=True)
    episodes=pd.read_csv(EPISODES)
    profiles=pd.read_csv(PROFILES).sort_values("close_ms")
    # Compute the five-minute setup structure using the same completed one-minute
    # bars that generated the event. The setup window ends before the confirmation bar.
    structs=[]
    for r in episodes.itertuples(index=False):
        i=int(r.setup_idx)
        if i<4: continue
        w=features.iloc[i-4:i+1]
        if len(w)!=5 or not (np.diff(w.minute_sec.to_numpy(dtype=np.int64))==60).all() or not w.valid_minute.all():
            continue
        lo=float(w.low_mid.min()); hi=float(w.high_mid.max())
        refclose=float(w.iloc[-1].close_mid)
        structs.append({"setup_minute_sec":int(r.setup_minute_sec),"trigger_minute_sec":int(r.trigger_minute_sec),
            "direction":r.direction,"cohort":r.cohort,"split":r.split,
            "setup_5m_low":lo,"setup_5m_high":hi,"setup_range_bps":(hi-lo)/refclose*10000})
    s=pd.DataFrame(structs)
    if s.empty: raise RuntimeError("No valid five-minute setup structures")
    s["trigger_close_ms"]=(s.trigger_minute_sec+60)*1000
    s=pd.merge_asof(s.sort_values("trigger_close_ms"),
        profiles[["close_ms","vp_1h_normal_poc_price","vp_1h_normal_vah_price"]].sort_values("close_ms"),
        left_on="trigger_close_ms",right_on="close_ms",direction="backward")
    s=s.drop(columns=["close_ms"])
    # The control experiment is long-only; the short mirror did not show a repeatable edge.
    s=s[(s.direction=="long")].copy()
    book=pd.read_parquet(BOOK,columns=["sec","mid","spread_bps"])
    book=book.dropna().sort_values("sec").drop_duplicates("sec").reset_index(drop=True)
    sec=book.sec.to_numpy(np.int64); mid=book.mid.to_numpy(float); spread=book.spread_bps.to_numpy(float)
    ledgers=[]; skiprows=[]
    for cfg in CONFIGS:
        for cohort in ["confirmed","setup_without_confirmation"]:
            subset=s[s.cohort.eq(cohort)].copy()
            ledger,skipped=replay_one(subset,sec,mid,spread,cfg)
            if len(ledger): ledgers.append(ledger)
            skiprows.append({"config":cfg["name"],"cohort":cohort,**skipped,"completed_trades":len(ledger)})
    if not ledgers: raise RuntimeError("No replay trades completed")
    trades=pd.concat(ledgers,ignore_index=True)
    trades.to_csv(OUT/"trade_ledger.csv",index=False)
    pd.DataFrame(skiprows).to_csv(OUT/"skipped_event_audit.csv",index=False)
    summaries=[]
    for (config,cohort,split),g in trades.groupby(["config","cohort","split"]):
        for fee in FEES:
            summaries.append({"config":config,"cohort":cohort,"split":split,**summarize(g,fee)})
    pd.DataFrame(summaries).to_csv(OUT/"replay_summary.csv",index=False)
    exits=pd.crosstab([trades.config,trades.cohort,trades.split],trades.exit_reason).reset_index()
    exits.to_csv(OUT/"exit_reason_counts.csv",index=False)
    daily=trades.assign(net2=trades.gross_net_bps-EXTRA_STRESS).groupby(
        ["config","cohort","split","decision_date"]).net2.mean().reset_index()
    daily.to_csv(OUT/"daily_mean_returns.csv",index=False)
    paired=[]; rng=np.random.default_rng(20261216)
    for (config,split),g in daily.groupby(["config","split"]):
        p=g.pivot(index="decision_date",columns="cohort",values="net2")
        if "confirmed" not in p or "setup_without_confirmation" not in p: continue
        p=p.dropna(subset=["confirmed","setup_without_confirmation"])
        diff=(p.confirmed-p.setup_without_confirmation).to_numpy()
        if len(diff)<5: continue
        boot=np.array([rng.choice(diff,size=len(diff),replace=True).mean() for _ in range(10000)])
        paired.append({"config":config,"split":split,"paired_days":len(diff),
          "mean_daily_confirmed_minus_control_bps":diff.mean(),
          "ci95_low":np.quantile(boot,.025),"ci95_high":np.quantile(boot,.975),
          "positive_difference_days":int((diff>0).sum())})
    pd.DataFrame(paired).to_csv(OUT/"paired_daily_bootstrap.csv",index=False)
    gaps=[]
    for (config,cohort,split),g in trades.groupby(["config","cohort","split"]):
        gaps.append({"config":config,"cohort":cohort,"split":split,"trades":len(g),
          "trades_with_gap_gt1s":int((g.path_gaps_gt1s>0).sum()),
          "trades_with_gap_gt2s":int((g.path_gaps_gt2s>0).sum()),
          "trades_with_gap_gt5s":int((g.path_gaps_gt5s>0).sum()),
          "max_path_gap_sec":int(g.max_path_gap_sec.max()),
          "median_path_coverage_pct":float(g.path_coverage_pct.median())})
    pd.DataFrame(gaps).to_csv(OUT/"path_gap_audit.csv",index=False)
    meta={
      "experiment":"EXP-0026C one-second execution replay of confirmed absorption longs vs unconfirmed setup controls",
      "episodes":"Strictly deduplicated EXP-0026B setup episodes before confirmation assignment; long side only",
      "entry":"First one-second snapshot strictly after the next completed one-minute close; buy at estimated ask",
      "structural_stop":"Below low of five completed one-minute bars ending at setup minute; buffer is 0.25 or 0.50 of the five-minute setup range",
      "profit_targets":"Entry-time normal-trade 1h POC or 1h VAH when above entry",
      "trailing":"Alternative configuration activates after +1R and trails high-water bid by 0.50R; original structural stop never loosens",
      "execution":"Estimated ask entry and bid exit from one-second sampled midpoint/spread; not guaranteed fills",
      "replay":"One position at a time per cohort/configuration; 180m hard safety cap only",
      "costs":"Observed spread crossing +2bps extra round-trip stress and 0/1/2bps-per-side fee sensitivities; funding excluded",
      "comparison":"Confirmed vs unconfirmed setup controls replayed with identical stop/target rules",
      "split":"October 1-20 development; October 21-31 previously inspected diagnostic, not pristine holdout",
      "limitations":["No queue position, partial fills, hidden liquidity or order-induced impact.",
        "Displayed depth can be cancelled; no institution or liquidation identity is known.",
        "One venue and one month; new dates required.",
        "One-second path is sampled midpoint/spread; intrasecond sequencing is unavailable."]
    }
    (OUT/"metadata.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps({"episodes":len(s),"confirmed":int((s.cohort=="confirmed").sum()),
      "controls":int((s.cohort=="setup_without_confirmation").sum()),
      "source_snapshots":len(book),"trade_rows":len(trades),"skip_audit":skiprows},indent=2),flush=True)

if __name__=="__main__":main()
