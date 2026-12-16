#!/usr/bin/env python3
"""EXP-0030C: matched event/control replay using observed OKX best bid/ask."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

IN=Path("input"); OUT=Path("research-output/exp0030c-profile-replay"); OUT.mkdir(parents=True,exist_ok=True)
MAX_HOLD=10800; MAX_DELAY=5; MAX_GAP=2
REFS=[f"vp_{tf}_normal_{p}_price" for tf in ("1h","4h","24h") for p in ("poc","vah","val")]
CONFIGS=[(b,e) for b in (0.25,0.5,1.0) for e in ("target","trail","target_or_trail")]
SPLIT_MS=int(pd.Timestamp("2026-10-21",tz="UTC").timestamp()*1000)

def boot_ci(x,seed=30030,n=5000):
    x=np.asarray(x,dtype=float); x=x[np.isfinite(x)]
    if len(x)<2:return [None,None]
    rng=np.random.default_rng(seed); means=np.empty(n)
    for i in range(n): means[i]=rng.choice(x,size=len(x),replace=True).mean()
    return [float(np.quantile(means,.025)),float(np.quantile(means,.975))]

def main():
    ev=pd.read_csv(IN/"reference_events.csv")
    pairs=pd.read_csv(IN/"matched_event_control_pairs.csv")
    prof=pd.read_csv(IN/"volume_profile_features.csv")
    panel=pd.read_parquet(IN/"btc_5m_panel_with_volume_profiles.parquet")
    book=pd.read_parquet(IN/"topbook_1s.parquet")
    for c in ("close_ms","open","high","low","close"):
        if c not in panel.columns: raise RuntimeError(f"Panel lacks required OHLC field {c}; found {list(panel.columns)[:30]}")
    required={"sec","bid_1_px","ask_1_px","mid","spread_bps","bid_depth_5","ask_depth_5"}
    if not required.issubset(book.columns): raise RuntimeError(f"Topbook missing {required-set(book.columns)}")
    # Causal profile event set; keep each exact reference/event/direction episode.
    ev=ev[(ev.reference.isin(REFS)) & ev.event.eq("touch") & ev.direction.isin(["long","short"])].copy()
    ev["close_ms"]=ev.close_ms.astype("int64")
    ev=ev.drop_duplicates(["close_ms","reference","event","direction"])
    prof["close_ms"]=prof.close_ms.astype("int64")
    panel["close_ms"]=panel.close_ms.astype("int64")
    profcols=["close_ms"]+[c for c in REFS if c in prof.columns]
    prof=prof[profcols]
    bars=panel[["close_ms","open","high","low","close"]].drop_duplicates("close_ms")
    ev=ev.merge(bars,on="close_ms",how="left",suffixes=("","_bar"),validate="many_to_one")
    # Event catalogue OHLC fields are preferred for the event bar; panel OHLC is the control bar.
    for c in ("open","high","low","close"):
        if c+"_bar" in ev: ev[c]=ev[c].where(ev[c].notna(),ev[c+"_bar"])
    ev=ev.merge(prof,on="close_ms",how="left",validate="many_to_one",suffixes=("","_profile"))
    ev["case_id"]=ev.close_ms.astype(str)+"|"+ev.reference.astype(str)+"|"+ev.direction.astype(str)
    events=ev.copy(); events["role"]="event"; events["decision_ms"]=events.close_ms
    # Matched controls inherit the exact event reference and direction but use their own
    # causal 5m bar, profile state and quote path.
    touch_pairs=pairs[(pairs.reference.isin(REFS)) & pairs.event.eq("touch")].copy()
    touch_pairs["event_close_ms"]=touch_pairs.event_close_ms.astype("int64")
    touch_pairs["control_close_ms"]=touch_pairs.control_close_ms.astype("int64")
    base=events[["close_ms","reference","direction","case_id"]].rename(columns={"close_ms":"event_close_ms"})
    cp=touch_pairs.merge(base,on=["event_close_ms","reference","direction"],how="inner")
    cp=cp.drop_duplicates(["case_id","control_close_ms"])
    controls=cp[["case_id","control_close_ms","reference","direction"]].rename(columns={"control_close_ms":"close_ms"})
    controls=controls.merge(bars,on="close_ms",how="left",validate="many_to_one")
    controls=controls.merge(prof,on="close_ms",how="left",validate="many_to_one")
    controls["role"]="control"; controls["event"]="matched_control"; controls["level"]=np.nan
    cases=pd.concat([events,controls],ignore_index=True,sort=False)
    cases=cases.dropna(subset=["open","high","low","close"])
    # Only replay when all 180m path is fully present and clean.
    book=book.dropna(subset=["sec","bid_1_px","ask_1_px"]).sort_values("sec").drop_duplicates("sec").reset_index(drop=True)
    sec=book.sec.to_numpy(np.int64); bid=book.bid_1_px.to_numpy(float); ask=book.ask_1_px.to_numpy(float)
    mid=book.mid.to_numpy(float); spr=book.spread_bps.to_numpy(float)
    gaps=np.diff(sec)
    if len(sec)<100000: raise RuntimeError("Top-of-book artifact unexpectedly small")
    led=[]; audit=[]
    for (buffer_frac,exit_style) in CONFIGS:
      for role in ("event","control"):
       x=cases[cases.role.eq(role)].sort_values("close_ms")
       next_free=-1
       for r in x.itertuples(index=False):
        d=int(r.close_ms//1000)
        if d<next_free:
         audit.append({"role":role,"case_id":r.case_id,"reference":r.reference,"reason":"overlap"}); continue
        i=int(np.searchsorted(sec,d,side="right"))
        if i>=len(sec) or sec[i]-d>MAX_DELAY:
         audit.append({"role":role,"case_id":r.case_id,"reference":r.reference,"reason":"entry_delay"}); continue
        endsec=int(sec[i]+MAX_HOLD); j=int(np.searchsorted(sec,endsec,side="left"))
        if j>=len(sec) or sec[j]<endsec:
         audit.append({"role":role,"case_id":r.case_id,"reference":r.reference,"reason":"incomplete_180m"}); continue
        path_gaps=np.diff(sec[i:j+1])
        if len(path_gaps) and int(path_gaps.max())>MAX_GAP:
         audit.append({"role":role,"case_id":r.case_id,"reference":r.reference,"reason":"path_gap"}); continue
        direction=r.direction; long=direction=="long"
        entry=float(ask[i] if long else bid[i])
        bar_range=float(r.high-r.low)
        if not np.isfinite(bar_range) or bar_range<=0 or not np.isfinite(entry) or entry<=0:
         audit.append({"role":role,"case_id":r.case_id,"reference":r.reference,"reason":"invalid_bar_or_entry"}); continue
        buffer=bar_range*buffer_frac
        stop=float(r.low-buffer if long else r.high+buffer)
        risk=entry-stop if long else stop-entry
        if risk<=0:
         audit.append({"role":role,"case_id":r.case_id,"reference":r.reference,"reason":"invalid_risk"}); continue
        # Select nearest causal opposing normal-source profile reference, excluding the
        # touched reference. 24h levels are used only where present and valid.
        candidates=[]
        for ref in REFS:
         if ref==r.reference: continue
         val=getattr(r,ref,None)
         if val is None or not np.isfinite(val): continue
         if (long and val>entry) or ((not long) and val<entry): candidates.append((abs(float(val)-entry),float(val),ref))
        target=min(candidates)[1] if candidates else None
        hi=entry; lo=entry; trail=None; active=False; exit_i=j; reason="safety_cap"
        for k in range(i,j+1):
         px=float(bid[k] if long else ask[k]) # executable liquidation side
         if long: hi=max(hi,px)
         else: lo=min(lo,px)
         favorable=(hi-entry if long else entry-lo)
         if exit_style in ("trail","target_or_trail") and favorable>=risk: active=True
         if active:
          trail=(max(stop,hi-risk*.5) if long else min(stop,lo+risk*.5))
         stop_hit=(px<=stop if long else px>=stop)
         trail_hit=bool(active and (px<=trail if long else px>=trail))
         target_hit=bool(target is not None and (px>=target if long else px<=target))
         if stop_hit or trail_hit:
          exit_i=k; reason="structural_stop" if stop_hit else "trailing_stop"; break
         if target_hit and exit_style in ("target","target_or_trail"):
          exit_i=k; reason="profile_target"; break
         if trail_hit and exit_style=="trail":
          exit_i=k; reason="trailing_stop"; break
        exit_px=float(bid[exit_i] if long else ask[exit_i])
        gross=(exit_px/entry-1)*10000 if long else (entry/exit_px-1)*10000
        path_mid=mid[i:exit_i+1]
        mfe=(np.nanmax(path_mid)/entry-1)*10000 if long else (entry/np.nanmin(path_mid)-1)*10000
        mae=(np.nanmin(path_mid)/entry-1)*10000 if long else (entry/np.nanmax(path_mid)-1)*10000
        led.append({"role":role,"case_id":r.case_id,"reference":r.reference,"event":r.event,
          "direction":direction,"buffer_fraction_of_5m_range":buffer_frac,"exit_style":exit_style,
          "decision_ms":int(r.close_ms),"decision_date":pd.to_datetime(r.close_ms,unit="ms",utc=True).strftime("%Y-%m-%d"),
          "entry_sec":int(sec[i]),"exit_sec":int(sec[exit_i]),"entry_delay_sec":int(sec[i]-d),
          "hold_seconds":int(sec[exit_i]-sec[i]),"entry_price":entry,"exit_price":exit_px,
          "initial_stop":stop,"initial_risk_bps":risk/entry*10000,"target_price":target,
          "target_reference":min(candidates)[2] if candidates else None,"exit_reason":reason,
          "gross_net_bps":gross,"net_R_gross":gross/(risk/entry*10000),"mfe_mid_bps":mfe,"mae_mid_bps":mae,
          "entry_spread_bps":float(spr[i]),"exit_spread_bps":float(spr[exit_i]),
          "entry_bid_depth_5":float(book.bid_depth_5.iloc[i]),"entry_ask_depth_5":float(book.ask_depth_5.iloc[i]),
          "max_path_gap_sec":int(path_gaps.max()) if len(path_gaps) else 0})
        next_free=int(sec[exit_i])
    if not led: raise RuntimeError("No completed trades; inspect coverage and matching inputs")
    trades=pd.DataFrame(led); trades.to_csv(OUT/"trade_ledger.csv",index=False)
    pd.DataFrame(audit).to_csv(OUT/"skipped_event_audit.csv",index=False)
    summaries=[]
    for (role,buf,style,split),g in trades.assign(split=lambda z:np.where(z.decision_ms<SPLIT_MS,"oct01_20_development","oct21_31_previously_inspected")).groupby(["role","buffer_fraction_of_5m_range","exit_style","split"]):
     for fee in (0,1,2):
      for stress in (0,1,2):
       net=g.gross_net_bps-2*fee-stress
       win=net[net>0]; loss=net[net<0]; days=g.assign(net=net).groupby("decision_date").net.mean()
       summaries.append({"role":role,"buffer_fraction":buf,"exit_style":style,"split":split,"trades":len(g),
        "active_days":g.decision_date.nunique(),"fee_per_side_bps":fee,"extra_roundtrip_slippage_bps":stress,
        "mean_net_bps":net.mean(),"median_net_bps":net.median(),"win_rate_pct":(net>0).mean()*100,
        "avg_win_bps":win.mean() if len(win) else None,"avg_loss_bps":loss.mean() if len(loss) else None,
        "avg_win_loss_ratio":win.mean()/abs(loss.mean()) if len(win) and len(loss) else None,
        "profit_factor":win.sum()/abs(loss.sum()) if len(loss) else None,"p10_net_bps":net.quantile(.1),
        "mean_R":(net/(g.initial_risk_bps)).mean(),"median_MFE_bps":g.mfe_mid_bps.median(),
        "median_MAE_bps":g.mae_mid_bps.median(),"median_hold_min":g.hold_seconds.median()/60,
        "daily_mean_ci95":boot_ci(days.to_numpy(),seed=30030+len(summaries))})
    pd.DataFrame(summaries).to_csv(OUT/"replay_summary.csv",index=False)
    # Pair at episode level: average available matched-control outcomes by event case.
    pair_rows=[]
    keys=["case_id","buffer_fraction_of_5m_range","exit_style","direction"]
    evtr=trades[trades.role.eq("event")]; ctr=trades[trades.role.eq("control")]
    for _,e in evtr.iterrows():
     c=ctr[(ctr.case_id==e.case_id)&(ctr.buffer_fraction_of_5m_range==e.buffer_fraction_of_5m_range)&(ctr.exit_style==e.exit_style)]
     if len(c):
      pair_rows.append({"case_id":e.case_id,"reference":e.reference,"direction":e.direction,"decision_date":e.decision_date,
        "buffer_fraction":e.buffer_fraction_of_5m_range,"exit_style":e.exit_style,"event_gross_bps":e.gross_net_bps,
        "mean_control_gross_bps":c.gross_net_bps.mean(),"event_minus_control_bps":e.gross_net_bps-c.gross_net_bps.mean(),
        "n_controls":len(c)})
    pd.DataFrame(pair_rows).to_csv(OUT/"paired_event_control.csv",index=False)
    meta={"experiment":"EXP-0030C profile-touch structural stop / dynamic target / trailing replay",
      "events":"Normal-source 1h/4h/24h POC/VAH/VAL touch labels only; matched controls from EXP-0030B v2.",
      "entry":"First exact top-of-book snapshot strictly after completed 5m close, within 5 seconds; long at ask, short at bid.",
      "exit":"Long liquidation at bid; short liquidation at ask. Initial stop beyond event 5m high/low by 0.25/0.5/1.0 of that candle range. Trail activates at +1R and follows 0.5R behind best executable-side price. Target is nearest available causal opposing 1h/4h/24h normal profile level excluding the touched reference. 180m is safety cap only.",
      "controls":"Up to three EXP-0030B v2 same-date/time-bucket, same-reference, pre-event-feature matched controls; replayed with same directional rule and own bar/profile state.",
      "costs":"Observed best bid/ask crossing plus fee sensitivities 0/1/2 bps per side and extra round-trip slippage stress 0/1/2 bps.",
      "execution_limitations":"Top-of-book sampled once per second; no queue priority, latency, partial fills, depth-walk/market impact, account-specific fee tier or funding cashflows. Small trade size cannot be assumed.",
      "splits":"Oct1-20 discovery; Oct21-31 already inspected and not pristine holdout.",
      "promotion":"None from October. Require untouched later dates, multiplicity-aware analysis and independent robustness before promotion."}
    (OUT/"metadata.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps({"cases":len(cases),"event_cases":int((cases.role=="event").sum()),"control_cases":int((cases.role=="control").sum()),
      "trades":len(trades),"skipped":len(audit),"summaries":len(summaries),"paired":len(pair_rows)},indent=2))
if __name__=="__main__": main()
