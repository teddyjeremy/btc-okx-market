#!/usr/bin/env python3
"""EXP-0039B: paired exit comparison on a common, exit-independent entry cohort."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

IN=Path("input"); OUT=Path("research-output/exp0039b-paired-flow-exits")
MAX_HOLD=10800; MAX_DELAY=5; MAX_GAP=2; BUFFER_FRAC=.5
SPLIT_MS=int(pd.Timestamp("2026-10-21",tz="UTC").timestamp()*1000)
REFS=[f"vp_{tf}_normal_{p}_price" for tf in ("1h","4h","24h") for p in ("poc","vah","val")]

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 ev=pd.read_csv(IN/"reference_events.csv")
 panel=pd.read_parquet(IN/"btc_5m_full_market_time_panel.parquet").sort_values("close_ms").reset_index(drop=True)
 prof=pd.read_csv(IN/"volume_profile_features.csv")
 book=pd.read_parquet(IN/"topbook_1s.parquet").dropna(subset=["sec","bid_1_px","ask_1_px"]).sort_values("sec").drop_duplicates("sec").reset_index(drop=True)
 needed=["close_ms","open","high","low","close","signed_flow"]
 if not set(needed).issubset(panel):raise RuntimeError(f"Missing panel fields: {set(needed)-set(panel)}")
 prof=prof[["close_ms"]+[c for c in REFS if c in prof]].drop_duplicates("close_ms")
 panel=panel.merge(prof,on="close_ms",how="left",validate="one_to_one")
 panel["close_ms"]=panel.close_ms.astype("int64")
 panel["ret_bps"]=np.log(panel.close/panel.open)*10000
 panel["flow"]=pd.to_numeric(panel.signed_flow,errors="coerce")
 panel["flow_abs"]=panel.flow.abs()
 # Directional progress in the aggressor's direction. Thresholds use only earlier completed bars.
 panel["aggressor_progress"]=np.sign(panel.flow)*panel.ret_bps
 panel["segment"]=panel.close_ms.diff().fillna(300000).ne(300000).cumsum()
 panel["flow_q75"]=panel.flow_abs.groupby(panel.segment).transform(lambda s:s.shift(1).rolling(288,min_periods=96).quantile(.75))
 panel["progress_q25"]=panel.aggressor_progress.groupby(panel.segment).transform(lambda s:s.shift(1).rolling(288,min_periods=96).quantile(.25))
 panel_idx={int(t):i for i,t in enumerate(panel.close_ms)}
 # Restrict to the same predeclared EXP-0035 event family; no threshold re-optimization.
 ev["close_ms"]=ev.close_ms.astype("int64")
 ev=ev[((ev.event=="failed_down")&ev.reference.isin(["vp_1h_normal_vah_price","vp_4h_normal_vah_price"]))|
       ((ev.event=="failed_up")&ev.reference.isin(["vp_1h_normal_val_price","vp_4h_normal_val_price"]))].drop_duplicates(["close_ms","reference","event","direction"]).sort_values("close_ms")
 sec=book.sec.to_numpy(np.int64);bid=book.bid_1_px.to_numpy(float);ask=book.ask_1_px.to_numpy(float)
 mid=book.mid.to_numpy(float);gaps=np.diff(sec)
 rows=[];audit=[]
 # Same entries and structural risk as EXP-0035. Only exit policy changes.
 for side in ("long","short"):
  for timing in ("immediate","next_5m_confirmation"):
   for style in ("target_only","target_or_trail","target_or_flow_invalidation"):
    next_free=-1
    for r in ev.itertuples(index=False):
     ems=int(r.close_ms);base=panel_idx.get(ems)
     if base is None:audit.append({"event_ms":ems,"side":side,"timing":timing,"reason":"missing_event_bar"});continue
     decision=ems;di=base
     if timing=="next_5m_confirmation":
      di=panel_idx.get(ems+300000)
      if di is None:audit.append({"event_ms":ems,"side":side,"timing":timing,"reason":"missing_next_bar"});continue
      nxt=panel.iloc[di]
      if not ((side=="long" and nxt.close>r.level) or (side=="short" and nxt.close<r.level)):
       audit.append({"event_ms":ems,"side":side,"timing":timing,"reason":"next_bar_not_confirmed"});continue
      decision=ems+300000
     if decision//1000<next_free:audit.append({"event_ms":ems,"side":side,"timing":timing,"reason":"overlap"});continue
     d=decision//1000;i=int(np.searchsorted(sec,d,side="right"))
     if i>=len(sec) or sec[i]-d>MAX_DELAY:audit.append({"event_ms":ems,"side":side,"timing":timing,"reason":"entry_delay"});continue
     end=int(sec[i]+MAX_HOLD);j=int(np.searchsorted(sec,end,side="left"))
     if j>=len(sec) or sec[j]<end:audit.append({"event_ms":ems,"side":side,"timing":timing,"reason":"incomplete_path"});continue
     maxgap=int(np.diff(sec[i:j+1]).max()) if j>i else 0
     if maxgap>MAX_GAP:audit.append({"event_ms":ems,"side":side,"timing":timing,"reason":"quote_gap","max_gap":maxgap});continue
     entry=float(ask[i] if side=="long" else bid[i])
     erange=float(panel.iloc[base].high-panel.iloc[base].low)
     if not np.isfinite(entry) or entry<=0 or not np.isfinite(erange) or erange<=0:
      audit.append({"event_ms":ems,"side":side,"timing":timing,"reason":"invalid_entry_or_range"});continue
     buffer=erange*BUFFER_FRAC
     stop=float(panel.iloc[base].low-buffer if side=="long" else panel.iloc[base].high+buffer)
     risk=entry-stop if side=="long" else stop-entry
     if risk<=0:audit.append({"event_ms":ems,"side":side,"timing":timing,"reason":"invalid_risk"});continue
     targets=[]
     for ref in REFS:
      if ref==r.reference or ref not in panel.columns:continue
      v=panel.iloc[di].get(ref,np.nan)
      if np.isfinite(v) and ((side=="long" and v>entry) or (side=="short" and v<entry)):targets.append((abs(float(v)-entry),float(v),ref))
     if not targets:audit.append({"event_ms":ems,"side":side,"timing":timing,"reason":"no_causal_target"});continue
     _,target,target_ref=min(targets)
     exit_idx=None;reason=None;best=entry;flow_trigger_ms=None
     # Map each completed 5m bar to the first quote at/after its close. No intrabar feature leakage.
     bar_ix=np.flatnonzero((panel.close_ms.to_numpy()>=int(sec[i]*1000+300000))&
                           (panel.close_ms.to_numpy()<=int(end*1000)))
     quote_to_bar={int(np.searchsorted(sec,int(panel.iloc[k].close_ms//1000),side="left")):int(k) for k in bar_ix}
     for k in range(i,j+1):
      px=float(bid[k] if side=="long" else ask[k])
      best=max(best,px) if side=="long" else min(best,px)
      # Hard structural invalidation always has priority at the observed quote.
      if (side=="long" and px<=stop) or (side=="short" and px>=stop):
       exit_idx=k;reason="structural_stop";break
      if (side=="long" and px>=target) or (side=="short" and px<=target):
       exit_idx=k;reason="profile_target";break
      if style=="target_or_trail":
       active=(best>=entry+risk) if side=="long" else (best<=entry-risk)
       trail=(best-.5*risk) if side=="long" else (best+.5*risk)
       if active and ((side=="long" and px<=trail) or (side=="short" and px>=trail)):
        exit_idx=k;reason="trailing_stop";break
      if style=="target_or_flow_invalidation":
       # Evaluate only after a full 5m bar closes and only after +0.5R favourable excursion.
       if (best>=entry+.5*risk if side=="long" else best<=entry-.5*risk):
        bi=quote_to_bar.get(k)
        if bi is not None:
          br=panel.iloc[bi]
          f=float(br.flow) if pd.notna(br.flow) else np.nan
          q=float(br.flow_q75) if pd.notna(br.flow_q75) else np.nan
          pr=float(br.aggressor_progress) if pd.notna(br.aggressor_progress) else np.nan
          pq=float(br.progress_q25) if pd.notna(br.progress_q25) else np.nan
          opposing=(f<0 if side=="long" else f>0)
          if opposing and np.isfinite(q) and np.isfinite(pq) and abs(f)>=q and pr<=pq:
           exit_idx=k;reason="opposing_flow_invalidation";flow_trigger_ms=int(br.close_ms)
        if exit_idx is not None:break

        if exit_idx is not None:break
     if exit_idx is None:exit_idx=j;reason="safety_cap"
     xp=float(bid[exit_idx] if side=="long" else ask[exit_idx])
     gross=(xp/entry-1)*10000 if side=="long" else (entry/xp-1)*10000
     rows.append({"event_ms":ems,"reference":r.reference,"event":r.event,"side":side,"timing":timing,"exit_style":style,
      "split":"oct01_20_development" if ems-300000<SPLIT_MS else "oct21_31_previously_inspected",
      "entry_sec":int(sec[i]),"exit_sec":int(sec[exit_idx]),"hold_min":(sec[exit_idx]-sec[i])/60,
      "entry":entry,"exit":xp,"stop":stop,"target":target,"target_reference":target_ref,"risk_bps":risk/entry*10000,
      "gross_bps":gross,"gross_R":gross/(risk/entry*10000),"exit_reason":reason,
      "flow_trigger_ms":flow_trigger_ms,"best_executable_price":best,"max_quote_gap_sec":maxgap})
     next_free=int(sec[i])+MAX_HOLD  # fixed cooldown; independent of exit policy
 trades=pd.DataFrame(rows)
 if trades.empty:raise RuntimeError("No trades produced")
 # Enforce a paired comparison: every exit policy must replay exactly the same entries.
 cohort_keys=["event_ms","reference","event","side","timing","split"]
 cohorts={style:set(map(tuple,g[cohort_keys].drop_duplicates().to_numpy()))
          for style,g in trades.groupby("exit_style")}
 if len(cohorts)!=3 or len({frozenset(v) for v in cohorts.values()})!=1:
  raise RuntimeError("Exit-policy entry cohorts differ; paired comparison invalid")
 common_cohort=trades[trades.exit_style=="target_only"][cohort_keys].drop_duplicates()
 common_cohort.to_csv(OUT/"common_entry_cohort.csv",index=False)
 trades.to_csv(OUT/"trade_ledger.csv",index=False);pd.DataFrame(audit).to_csv(OUT/"skipped_audit.csv",index=False)
 summaries=[]
 for key,g in trades.groupby(["reference","event","side","timing","exit_style","split"]):
  for fee in (0,1,2):
   for slip in (0,1,2):
    net=g.gross_bps-2*fee-slip;w=net[net>0];l=net[net<0]
    summaries.append({"reference":key[0],"event":key[1],"side":key[2],"timing":key[3],"exit_style":key[4],"split":key[5],
     "n":len(g),"mean_net_bps":net.mean(),"median_net_bps":net.median(),"win_rate_pct":(net>0).mean()*100,
     "avg_win_loss_ratio":w.mean()/abs(l.mean()) if len(w) and len(l) else None,
     "profit_factor":w.sum()/abs(l.sum()) if len(l) else None,"p10_net_bps":net.quantile(.1),
     "mean_R":(net/g.risk_bps).mean(),"median_hold_min":g.hold_min.median(),
     "flow_invalidation_exits":int((g.exit_reason=="opposing_flow_invalidation").sum()),
     "stop_exits":int((g.exit_reason=="structural_stop").sum()),"target_exits":int((g.exit_reason=="profile_target").sum()),
     "fee_bps_per_side":fee,"extra_slippage_bps_roundtrip":slip})
 pd.DataFrame(summaries).to_csv(OUT/"exit_policy_summary.csv",index=False)
 meta={"experiment":"EXP-0039B paired exit comparison with common exit-independent entry cohort",
  "event_count":len(ev),"trade_rows":len(trades),"unique_events":int(trades.event_ms.nunique()),"skipped_rows":len(audit),
  "coverage":{"panel_first":str(pd.to_datetime(panel.close_ms.min(),unit="ms",utc=True)),"panel_last":str(pd.to_datetime(panel.close_ms.max(),unit="ms",utc=True)),
   "topbook_first":str(pd.to_datetime(sec.min(),unit="s",utc=True)),"topbook_last":str(pd.to_datetime(sec.max(),unit="s",utc=True))},
  "entry_and_stop":"Frozen EXP-0035 event families, entry timings and event-range structural stop; no entry or stop threshold retuning. A fixed 180m cooldown from entry, independent of exit outcome, enforces a common entry cohort.",
  "exit_policies":["target only","target or +1R activated 0.5R trail","target or completed-5m opposing high-flow/weak-progress invalidation after +0.5R favourable excursion"],
  "flow_rule":"Opposing signed flow >= past-only 24h rolling 75th percentile and aggressor-direction progress <= past-only rolling 25th percentile; evaluated only on completed 5m bars, with trigger at first quote at/after bar close.",
  "costs":"Observed top-of-book crossing plus 0/1/2bps fee per side and 0/1/2bps extra round-trip slippage sensitivity.",
  "safety":"180m maximum path and fixed 180m entry cooldown after each accepted entry, regardless of exit time; this ensures identical entry cohorts across exit policies. Full path and max 2s quote gap required.",
  "limitations":["No queue priority, latency, partial fills, market impact, account-specific fee tier or exact funding cashflows.",
   "Top-of-book sampled at 1s; not guaranteed fills. October21-31 already inspected, not pristine holdout.",
   "Flow invalidation is a public aggregate proxy, not identification of a trader or proof of absorption.",
   "This is exit-policy research on a failed-reclaim event family previously rejected as an entry edge; no candidate promotion."]}
 (OUT/"metadata.json").write_text(json.dumps(meta,indent=2))
 print(json.dumps(meta,indent=2),flush=True)
if __name__=="__main__":main()
