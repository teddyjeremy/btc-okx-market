#!/usr/bin/env python3
"""EXP-0035 exact-quote replay of failed profile reclaims, labelled vs counter side."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

IN=Path("input")
OUT=Path("research-output/exp0035-failed-reclaim-counter-side")
MAX_HOLD=10800
MAX_DELAY=5
MAX_GAP=2
BUFFER_FRAC=0.5
HORIZONS=(15,30,60,180)
PROFILE_REFS=[f"vp_{tf}_normal_{p}_price" for tf in ("1h","4h","24h") for p in ("poc","vah","val")]
SPLIT_MS=int(pd.Timestamp("2026-10-21",tz="UTC").timestamp()*1000)

def first_true(mask):
    ix=np.flatnonzero(mask)
    return int(ix[0]) if len(ix) else None

def boot_ci(values,seed,n=3000):
    a=np.asarray(values,float);a=a[np.isfinite(a)]
    if len(a)<8:return [None,None]
    rng=np.random.default_rng(seed);b=np.empty(n)
    for i in range(n):b[i]=rng.choice(a,size=len(a),replace=True).mean()
    return [float(np.quantile(b,.025)),float(np.quantile(b,.975))]

def replay_one(sec,bid,ask,mid,spread,i,j,side,entry,stop,target,exit_style):
    px=bid[i:j+1] if side=="long" else ask[i:j+1]
    path_mid=mid[i:j+1]
    if side=="long":
        fav=np.maximum.accumulate(px)
        active=fav>=entry+(entry-stop)
        trail=fav-(entry-stop)*.5
        stop_mask=px<=stop
        trail_mask=active&(px<=trail) if exit_style=="target_or_trail" else np.zeros(len(px),bool)
        target_mask=px>=target
        mfe=(np.max(path_mid)/entry-1)*10000
        mae=(np.min(path_mid)/entry-1)*10000
    else:
        fav=np.minimum.accumulate(px)
        risk=stop-entry
        active=fav<=entry-risk
        trail=fav+risk*.5
        stop_mask=px>=stop
        trail_mask=active&(px>=trail) if exit_style=="target_or_trail" else np.zeros(len(px),bool)
        target_mask=px<=target
        mfe=(entry/np.min(path_mid)-1)*10000
        mae=(entry/np.max(path_mid)-1)*10000
    stop_i=first_true(stop_mask);trail_i=first_true(trail_mask);target_i=first_true(target_mask)
    candidates=[(k,n) for k,n in ((stop_i,"structural_stop"),(trail_i,"trailing_stop"),(target_i,"profile_target")) if k is not None]
    if candidates:
        exit_rel,reason=min(candidates,key=lambda z:z[0])
    else:
        exit_rel=len(px)-1;reason="safety_cap"
    exit_idx=i+exit_rel
    exit_px=float(bid[exit_idx] if side=="long" else ask[exit_idx])
    gross=(exit_px/entry-1)*10000 if side=="long" else (entry/exit_px-1)*10000
    risk_bps=(entry-stop)/entry*10000 if side=="long" else (stop-entry)/entry*10000
    return {"exit_idx":exit_idx,"exit_price":exit_px,"gross_bps":gross,"risk_bps":risk_bps,
      "gross_R":gross/risk_bps if risk_bps>0 else np.nan,"mfe_mid_bps":mfe,"mae_mid_bps":mae,"exit_reason":reason}

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    ev=pd.read_csv(IN/"reference_events.csv")
    panel=pd.read_parquet(IN/"btc_5m_full_market_time_panel.parquet").sort_values("close_ms").reset_index(drop=True)
    prof=pd.read_csv(IN/"volume_profile_features.csv")
    book=pd.read_parquet(IN/"topbook_1s.parquet").dropna(subset=["sec","bid_1_px","ask_1_px"]).sort_values("sec").drop_duplicates("sec").reset_index(drop=True)
    required={"close_ms","open","high","low","close","spread_bps"}
    if not required.issubset(panel.columns):raise RuntimeError(f"Panel missing {required-set(panel.columns)}")
    bcols={"sec","bid_1_px","ask_1_px","mid","spread_bps"}
    if not bcols.issubset(book.columns):raise RuntimeError(f"Topbook missing {bcols-set(book.columns)}")
    profcols=["close_ms"]+[c for c in PROFILE_REFS if c in prof.columns]
    prof=prof[profcols].drop_duplicates("close_ms")
    panel=panel.merge(prof,on="close_ms",how="left",suffixes=("","_profile"),validate="one_to_one")
    panel["close_ms"]=panel.close_ms.astype("int64")
    panel_idx={int(t):i for i,t in enumerate(panel.close_ms)}
    # The event's level was frozen from the preceding completed 5m bar.
    ev["close_ms"]=ev.close_ms.astype("int64")
    ev=ev[((ev.event=="failed_down")&ev.reference.isin(["vp_1h_normal_vah_price","vp_4h_normal_vah_price"]))|
          ((ev.event=="failed_up")&ev.reference.isin(["vp_1h_normal_val_price","vp_4h_normal_val_price"]))].copy()
    ev=ev.drop_duplicates(["close_ms","reference","event","direction"]).sort_values("close_ms")
    if ev.empty:raise RuntimeError("No predeclared failed-reclaim events found")
    book=book.sort_values("sec").reset_index(drop=True)
    sec=book.sec.to_numpy(np.int64);bid=book.bid_1_px.to_numpy(float);ask=book.ask_1_px.to_numpy(float)
    mid=book.mid.to_numpy(float);spread=book.spread_bps.to_numpy(float)
    gaps=np.diff(sec)
    ledger=[];audit=[]
    configurations=[(side,timing,style) for side in ("long","short")
      for timing in ("immediate","next_5m_confirmation") for style in ("target_only","target_or_trail")]
    for side,timing,style in configurations:
        next_free=-1
        for r in ev.itertuples(index=False):
            event_ms=int(r.close_ms);base_idx=panel_idx.get(event_ms)
            if base_idx is None:
                audit.append({"event_ms":event_ms,"side":side,"timing":timing,"reason":"missing_event_bar"});continue
            decision_ms=event_ms
            if timing=="next_5m_confirmation":
                next_idx=panel_idx.get(event_ms+300000)
                if next_idx is None:
                    audit.append({"event_ms":event_ms,"side":side,"timing":timing,"reason":"missing_next_5m_bar"});continue
                nxt=panel.iloc[next_idx]
                accepted=(float(nxt.close)>float(r.level)) if side=="long" else (float(nxt.close)<float(r.level))
                if not accepted:
                    audit.append({"event_ms":event_ms,"side":side,"timing":timing,"reason":"next_5m_not_confirmed"});continue
                decision_ms=event_ms+300000
                decision_idx=next_idx
            else:
                decision_idx=base_idx
            if decision_ms//1000<next_free:
                audit.append({"event_ms":event_ms,"side":side,"timing":timing,"reason":"overlap"});continue
            d=decision_ms//1000
            i=int(np.searchsorted(sec,d,side="right"))
            if i>=len(sec) or sec[i]-d>MAX_DELAY:
                audit.append({"event_ms":event_ms,"side":side,"timing":timing,"reason":"entry_delay"});continue
            endsec=int(sec[i]+MAX_HOLD);j=int(np.searchsorted(sec,endsec,side="left"))
            if j>=len(sec) or sec[j]<endsec:
                audit.append({"event_ms":event_ms,"side":side,"timing":timing,"reason":"incomplete_180m"});continue
            path_gaps=np.diff(sec[i:j+1])
            maxgap=int(path_gaps.max()) if len(path_gaps) else 0
            if maxgap>MAX_GAP:
                audit.append({"event_ms":event_ms,"side":side,"timing":timing,"reason":"path_gap","max_gap":maxgap});continue
            entry=float(ask[i] if side=="long" else bid[i])
            event_high=float(panel.iloc[base_idx].high);event_low=float(panel.iloc[base_idx].low)
            event_range=event_high-event_low
            if not np.isfinite(event_range) or event_range<=0 or not np.isfinite(entry) or entry<=0:
                audit.append({"event_ms":event_ms,"side":side,"timing":timing,"reason":"invalid_event_range_or_entry"});continue
            buffer=event_range*BUFFER_FRAC
            stop=float(event_low-buffer if side=="long" else event_high+buffer)
            risk=entry-stop if side=="long" else stop-entry
            if risk<=0:
                audit.append({"event_ms":event_ms,"side":side,"timing":timing,"reason":"invalid_stop_risk"});continue
            row=panel.iloc[decision_idx]
            targets=[]
            for ref in PROFILE_REFS:
                if ref==r.reference or ref not in panel.columns:continue
                val=row.get(ref,np.nan)
                if not np.isfinite(val):continue
                if (side=="long" and val>entry) or (side=="short" and val<entry):
                    targets.append((abs(float(val)-entry),float(val),ref))
            if not targets:
                audit.append({"event_ms":event_ms,"side":side,"timing":timing,"reason":"no_causal_opposing_profile_target"});continue
            _,target,target_ref=min(targets)
            result=replay_one(sec,bid,ask,mid,spread,i,j,side,entry,stop,target,style)
            xi=result["exit_idx"]
            entry_delay=int(sec[i]-d)
            ledger.append({"event_ms":event_ms,"decision_ms":decision_ms,"reference":r.reference,"event":r.event,
             "label_direction":r.direction,"trade_side":side,"side_alignment":"labelled" if side==r.direction else "counter",
             "entry_timing":timing,"exit_style":style,"split":"oct01_20_development" if event_ms-300000<SPLIT_MS else "oct21_31_previously_inspected",
             "entry_sec":int(sec[i]),"exit_sec":int(sec[xi]),"entry_delay_sec":entry_delay,"hold_seconds":int(sec[xi]-sec[i]),
             "entry_price":entry,"exit_price":result["exit_price"],"stop_price":stop,"risk_bps":result["risk_bps"],
             "target_price":target,"target_reference":target_ref,"exit_reason":result["exit_reason"],
             "gross_bps":result["gross_bps"],"gross_R":result["gross_R"],"mfe_mid_bps":result["mfe_mid_bps"],
             "mae_mid_bps":result["mae_mid_bps"],"entry_spread_bps":float(spread[i]),"exit_spread_bps":float(spread[xi]),
             "max_path_gap_sec":maxgap})
            next_free=int(sec[xi])
    if not ledger:raise RuntimeError("No exact-quote trades completed")
    trades=pd.DataFrame(ledger);trades.to_csv(OUT/"trade_ledger.csv",index=False)
    pd.DataFrame(audit).to_csv(OUT/"skipped_event_audit.csv",index=False)
    summaries=[]
    for key,g in trades.groupby(["reference","event","label_direction","trade_side","side_alignment","entry_timing","exit_style","split"]):
        for fee in (0,1,2):
            for slip in (0,1,2):
                net=g.gross_bps-2*fee-slip
                wins=net[net>0];losses=net[net<0]
                daily=g.assign(net=net).groupby(pd.to_datetime(g.event_ms-300000,unit="ms",utc=True).dt.strftime("%Y-%m-%d")).net.mean()
                summaries.append({"reference":key[0],"event":key[1],"label_direction":key[2],"trade_side":key[3],
                 "side_alignment":key[4],"entry_timing":key[5],"exit_style":key[6],"split":key[7],"trades":len(g),
                 "active_dates":int(pd.to_datetime(g.event_ms-300000,unit="ms",utc=True).dt.strftime("%Y-%m-%d").nunique()),"fee_per_side_bps":fee,"extra_roundtrip_slippage_bps":slip,
                 "mean_net_bps":float(net.mean()),"median_net_bps":float(net.median()),"win_rate_pct":float((net>0).mean()*100),
                 "avg_win_bps":float(wins.mean()) if len(wins) else None,"avg_loss_bps":float(losses.mean()) if len(losses) else None,
                 "avg_win_loss_ratio":float(wins.mean()/abs(losses.mean())) if len(wins) and len(losses) else None,
                 "profit_factor":float(wins.sum()/abs(losses.sum())) if len(losses) else None,"p10_net_bps":float(net.quantile(.1)),
                 "mean_R":float((net/g.risk_bps).mean()),"median_MFE_bps":float(g.mfe_mid_bps.median()),
                 "median_MAE_bps":float(g.mae_mid_bps.median()),"median_hold_min":float(g.hold_seconds.median()/60),
                 "daily_mean_ci95":boot_ci(daily.to_numpy(),80000+len(summaries))})
    pd.DataFrame(summaries).to_csv(OUT/"replay_summary.csv",index=False)
    meta={"experiment":"EXP-0035 failed profile reclaim labelled-side vs counter-side exact quote replay",
      "events":"Frozen prior-5m-bar failed_down at 1h/4h VAH and failed_up at 1h/4h VAL; each event replayed both long and short.",
      "entries":"Immediate first quote after event close or after next completed 5m bar confirms the trade side relative to frozen event level; first quote within 5s.",
      "execution":"Long entry ask/exit bid; short entry bid/exit ask; 1s sampled exact top-of-book. Full 180m path required and maximum quote gap 2s.",
      "risk":"Stop beyond event candle sweep extreme by 0.5 × event candle range. Target nearest causal opposing 1h/4h/24h normal-source POC/VAH/VAL at decision close. Trail alternative activates at +1R and trails 0.5R behind best executable-side price. 180m safety cap.",
      "costs":"Observed spread crossing plus 0/1/2bps fee per side and 0/1/2bps extra round-trip slippage sensitivity.",
      "limitations":["No queue priority, partial fills, latency, market impact or account-specific fee tier.",
       "No funding cashflows included; exact funding timestamps and holding-time cashflows need separate reconstruction.",
       "One position at a time per trade-side/timing/exit configuration; overlapping cases are skipped.",
       "October21-31 is previously inspected, not a pristine holdout.",
       "This is a post-hoc hypothesis generated after EXP-0034 discovery and is exploratory, not a promoted setup."]}
    (OUT/"metadata.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps({"event_cases":len(ev),"trades":len(trades),"skipped":len(audit),"summary_rows":len(summaries)},indent=2),flush=True)

if __name__=="__main__":main()
