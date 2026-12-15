#!/usr/bin/env python3
"""EXP-0018: non-overlapping one-second replay of the frozen EXP-0017 short lead."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

PANEL=Path("input/btc_5m_full_market_time_panel.parquet")
SOURCE=Path("input/q3_joined.parquet")
OUT=Path("research-output/exp0018-candidate-short-replay")
OUT.mkdir(parents=True,exist_ok=True)

# Frozen from EXP-0017 development data; do not re-optimise.
VOL_Q25=16.269240521602423
VOL_Q75=36.964835953205835
RET4H_Q75=32.089455228193822
EXTRA_SLIPPAGE_STRESS_BPS=2.0
FEE_PER_SIDE_SCENARIOS_BPS=(0.0,1.0,2.0)
TIME_EXITS_MIN=(30,60,90,120,180)
STOP_TARGETS=((20.0,30.0),(30.0,45.0),(40.0,60.0))
MAX_ENTRY_DELAY_SEC=5
MAX_EXIT_DELAY_SEC=5

def metrics(g,fee_side):
 x=g.sort_values("entry_sec").copy()
 net=x.gross_net_bps-EXTRA_SLIPPAGE_STRESS_BPS-2*fee_side
 wins=net[net>0]; losses=net[net<0]
 cum=net.cumsum().to_numpy()
 peak=np.maximum.accumulate(np.r_[0.0,cum])[1:]
 dd=peak-cum
 streak=0; max_streak=0
 for v in net:
  if v<0: streak+=1; max_streak=max(max_streak,streak)
  else: streak=0
 gp=float(wins.sum()); gl=float(-losses.sum())
 return {
  "trades":len(x),"active_days":int(x.decision_date.nunique()),
  "mean_net_bps":float(net.mean()) if len(net) else None,
  "median_net_bps":float(net.median()) if len(net) else None,
  "win_rate_pct":float((net>0).mean()*100) if len(net) else None,
  "average_win_bps":float(wins.mean()) if len(wins) else None,
  "average_loss_bps":float(losses.mean()) if len(losses) else None,
  "profit_factor":gp/gl if gl>0 else None,
  "sum_net_bps":float(net.sum()) if len(net) else None,
  "max_drawdown_bps":float(dd.max()) if len(dd) else None,
  "max_losing_streak":max_streak,
  "p10_net_bps":float(net.quantile(.10)) if len(net) else None,
  "p90_net_bps":float(net.quantile(.90)) if len(net) else None,
  "fee_per_side_bps":fee_side,
 }

def run_replay(signals,source,config_name,horizon_min,stop_bps=None,target_bps=None):
 sec=source.sec.to_numpy(np.int64)
 mid=source.mid.to_numpy(float)
 spread=source.spread_bps.to_numpy(float)
 bid_depth=source.bid_depth_10.to_numpy(float)
 ask_depth=source.ask_depth_10.to_numpy(float)
 ledger=[]
 next_free_sec=-1
 for row in signals.sort_values("close_ms").itertuples(index=False):
  decision_sec=int(row.close_ms//1000)
  if decision_sec<next_free_sec: continue
  ei=int(np.searchsorted(sec,decision_sec,side="right"))
  if ei>=len(sec): continue
  delay=int(sec[ei]-decision_sec)
  if delay<1 or delay>MAX_ENTRY_DELAY_SEC: continue
  if not np.isfinite(mid[ei]) or not np.isfinite(spread[ei]): continue
  entry_mid=mid[ei]; entry_spread=spread[ei]
  entry_bid=entry_mid*(1-entry_spread/20000)
  end_sec=int(sec[ei]+horizon_min*60)
  end_idx=int(np.searchsorted(sec,end_sec,side="left"))
  if end_idx>=len(sec) or int(sec[end_idx]-end_sec)>MAX_EXIT_DELAY_SEC: continue
  exit_idx=end_idx; reason="time"
  # Snapshot-level executable ask triggers. Intrasecond order is unavailable.
  if stop_bps is not None and target_bps is not None:
   path_ask=mid[ei:end_idx+1]*(1+spread[ei:end_idx+1]/20000)
   path_pnl=(entry_bid/path_ask-1)*10000
   stop_hits=np.flatnonzero(path_pnl<=-stop_bps)
   target_hits=np.flatnonzero(path_pnl>=target_bps)
   first_stop=int(stop_hits[0]) if len(stop_hits) else None
   first_target=int(target_hits[0]) if len(target_hits) else None
   if first_stop is not None and (first_target is None or first_stop<=first_target):
    exit_idx=ei+first_stop; reason="stop"
   elif first_target is not None:
    exit_idx=ei+first_target; reason="target"
  exit_mid=mid[exit_idx]; exit_spread=spread[exit_idx]
  if not np.isfinite(exit_mid) or not np.isfinite(exit_spread): continue
  exit_ask=exit_mid*(1+exit_spread/20000)
  gross=(entry_bid/exit_ask-1)*10000
  path_mid=mid[ei:exit_idx+1]
  path_sec=sec[ei:exit_idx+1]
  if len(path_mid)==0: continue
  path_gaps=np.diff(path_sec)
  max_path_gap=int(path_gaps.max()) if len(path_gaps) else 0
  gaps_gt1=int(np.sum(path_gaps>1))
  gaps_gt2=int(np.sum(path_gaps>2))
  gaps_gt5=int(np.sum(path_gaps>5))
  expected_path_seconds=int(path_sec[-1]-path_sec[0]+1)
  path_coverage_pct=float(len(path_sec)/expected_path_seconds*100) if expected_path_seconds>0 else None
  trigger_gap_sec=int(sec[exit_idx]-sec[exit_idx-1]) if reason in ("stop","target") and exit_idx>ei else 0
  mfe=float((entry_mid/np.nanmin(path_mid)-1)*10000)
  mae=float((np.nanmax(path_mid)/entry_mid-1)*10000)
  eb=float(bid_depth[ei]); xa=float(ask_depth[exit_idx])
  ledger.append({
   "config":config_name,"horizon_min":horizon_min,"stop_bps":stop_bps,"target_bps":target_bps,
   "decision_ms":int(row.close_ms),"decision_date":pd.to_datetime(row.close_ms,unit="ms",utc=True).strftime("%Y-%m-%d"),
   "entry_sec":int(sec[ei]),"exit_sec":int(sec[exit_idx]),"entry_delay_sec":delay,
   "exit_delay_sec":int(sec[exit_idx]-end_sec) if reason=="time" else None,
   "exit_reason":reason,"entry_mid":entry_mid,"entry_bid":entry_bid,
   "exit_mid":exit_mid,"exit_ask":exit_ask,"entry_spread_bps":entry_spread,
   "exit_spread_bps":exit_spread,"gross_net_bps":gross,"mfe_mid_bps":mfe,"mae_mid_bps":mae,
   "path_max_gap_sec":max_path_gap,"path_gap_count_gt1s":gaps_gt1,
   "path_gap_count_gt2s":gaps_gt2,"path_gap_count_gt5s":gaps_gt5,
   "path_coverage_pct":path_coverage_pct,"stop_target_trigger_gap_sec":trigger_gap_sec,
   "stop_target_trigger_gap_gt1s":bool(trigger_gap_sec>1),
   "entry_bid_depth10_contracts":eb,"exit_ask_depth10_contracts":xa,
   "one_contract_entry_depth_share":1/eb if eb>0 else None,
   "five_contract_entry_depth_share":5/eb if eb>0 else None,
   "ten_contract_entry_depth_share":10/eb if eb>0 else None,
   "one_contract_exit_depth_share":1/xa if xa>0 else None,
   "five_contract_exit_depth_share":5/xa if xa>0 else None,
   "ten_contract_exit_depth_share":10/xa if xa>0 else None,
  })
  next_free_sec=int(sec[exit_idx])
 return pd.DataFrame(ledger)

def main():
 if not PANEL.exists():raise FileNotFoundError(PANEL)
 if not SOURCE.exists():raise FileNotFoundError(SOURCE)
 panel=pd.read_parquet(PANEL,columns=["close_ms",VOLCOL,"5m_ret_48_bars_bps"])
 # VOLCOL assigned below to keep the frozen feature name explicit.
 panel=panel.dropna(subset=["close_ms","5m_realized_vol_12_bars_bps","5m_ret_48_bars_bps"]).copy()
 panel["split"]=np.where(panel.close_ms<pd.Timestamp("2026-10-21",tz="UTC").value//1_000_000,
                         "development_oct01_20","later_period_previously_inspected_oct21_31")
 panel["candidate"]=(panel["5m_realized_vol_12_bars_bps"].between(VOL_Q25,VOL_Q75,inclusive="both")&
                     (panel["5m_ret_48_bars_bps"]>RET4H_Q75))
 panel["four_hour_up"]=panel["5m_ret_48_bars_bps"]>RET4H_Q75
 panel["all_short"]=True
 source=pd.read_parquet(SOURCE,columns=["sec","mid","spread_bps","bid_depth_10","ask_depth_10"])
 source=source.dropna(subset=["sec","mid","spread_bps"]).sort_values("sec").drop_duplicates("sec").reset_index(drop=True)
 if len(source)<1000:raise ValueError("Unexpectedly small one-second source")
 # The one-second feed is a sampled visible-book snapshot; depth shares are diagnostics,
 # not a full VWAP/market-impact calculation.
 signal_sets={
  "candidate_mid_vol_4h_up":panel[panel.candidate],
  "four_hour_up_only":panel[panel.four_hour_up],
  "unfiltered_all_5m_closes":panel[panel.all_short],
 }
 ledgers=[]
 for name,signals in signal_sets.items():
  horizons=TIME_EXITS_MIN if name!="unfiltered_all_5m_closes" else (60,)
  for h in horizons:
   x=run_replay(signals,source,name,h)
   if len(x):ledgers.append(x)
  if name=="candidate_mid_vol_4h_up":
   for stop,target in STOP_TARGETS:
    x=run_replay(signals,source,f"candidate_stop{int(stop)}_target{int(target)}",60,stop,target)
    if len(x):ledgers.append(x)
 if not ledgers:raise ValueError("No completed trades were generated")
 trades=pd.concat(ledgers,ignore_index=True)
 trades["split"]=np.where(trades.decision_ms<pd.Timestamp("2026-10-21",tz="UTC").value//1_000_000,
                          "development_oct01_20","later_period_previously_inspected_oct21_31")
 trades.to_csv(OUT/"trade_ledger.csv",index=False)
 # Retain path coverage and snapshot-gap diagnostics per configuration.
 gap_rows=[]
 for keys,g in trades.groupby(["config","horizon_min","stop_bps","target_bps","split"],dropna=False):
  gap_rows.append({
   "config":keys[0],"horizon_min":int(keys[1]),"stop_bps":keys[2],"target_bps":keys[3],"split":keys[4],
   "trades":len(g),"trades_with_gap_gt1s":int((g.path_gap_count_gt1s>0).sum()),
   "trades_with_gap_gt2s":int((g.path_gap_count_gt2s>0).sum()),
   "trades_with_gap_gt5s":int((g.path_gap_count_gt5s>0).sum()),
   "max_observed_path_gap_sec":int(g.path_max_gap_sec.max()),
   "median_path_coverage_pct":float(g.path_coverage_pct.median()),
   "stop_target_triggers_after_gap_gt1s":int(g.stop_target_trigger_gap_gt1s.sum()),
  })
 pd.DataFrame(gap_rows).to_csv(OUT/"path_gap_audit.csv",index=False)
 summaries=[]
 for (config,h,stop,target,split),g in trades.groupby(["config","horizon_min","stop_bps","target_bps","split"],dropna=False):
  for fee in FEE_PER_SIDE_SCENARIOS_BPS:
   summaries.append({"config":config,"horizon_min":int(h),"stop_bps":stop,"target_bps":target,
    "split":split,**metrics(g,fee)})
 pd.DataFrame(summaries).to_csv(OUT/"replay_summary.csv",index=False)
 daily=[]
 for (config,h,split,date),g in trades.groupby(["config","horizon_min","split","decision_date"]):
  for fee in FEE_PER_SIDE_SCENARIOS_BPS:
   net=g.gross_net_bps-EXTRA_SLIPPAGE_STRESS_BPS-2*fee
   daily.append({"config":config,"horizon_min":int(h),"split":split,"date":date,
    "fee_per_side_bps":fee,"trades":len(g),"net_sum_bps":float(net.sum()),
    "net_mean_bps":float(net.mean()),"win_rate_pct":float((net>0).mean()*100)})
 pd.DataFrame(daily).to_csv(OUT/"daily_performance.csv",index=False)
 meta={
  "experiment":"EXP-0018 non-overlapping candidate short replay",
  "source":"EXP-0007 one-second joined market/book source",
  "panel":"EXP-0014 full-market time panel",
  "candidate_thresholds_frozen_from_EXP0017_development":{
   "5m_realized_vol_12_bars_bps_q25":VOL_Q25,
   "5m_realized_vol_12_bars_bps_q75":VOL_Q75,
   "5m_ret_48_bars_bps_q75":RET4H_Q75},
  "signal":"Short after completed 5m close when 5m-derived 1h volatility is within development Q25-Q75 and 5m-derived 4h return is above development Q75",
  "entry":"First one-second observed book snapshot strictly after signal close; marketable short at estimated bid",
  "exit":"Marketable cover at estimated ask; time exits 30/60/90/120/180m; candidate-only stop/target 20/30, 30/45, 40/60 bps with 60m max hold",
  "positioning":"One position at a time per configuration; next signal accepted only after prior exit timestamp",
  "costs":"Observed entry/exit half-spread crossing plus additional 2bps round-trip stress; fee sensitivity 0/1/2bps per side; funding excluded",
  "depth":"Top-10 opposing depth and 1/5/10-contract depth-share diagnostics recorded; not a full depth-based VWAP impact estimate",
  "path":"One-second midpoint snapshots; per-trade path gap counts, maximum gap, coverage and stop/target trigger gap are exported; MFE/MAE are midpoint path diagnostics; intrasecond sequence remains unknown",
  "split":"Oct1-20 development; Oct21-31 previously inspected replication, not untouched OOS",
  "limitations":"One venue, one month, no exact queue position, partial fills or funding cashflows; no strategy promotion."
 }
 (OUT/"metadata.json").write_text(json.dumps(meta,indent=2))
 print(json.dumps({"source_rows":len(source),"panel_rows":len(panel),"candidate_signals":int(panel.candidate.sum()),
  "trade_rows":len(trades),"configs":trades.config.value_counts().to_dict()},indent=2),flush=True)

# Feature name is intentionally declared once here.
VOLCOL="5m_realized_vol_12_bars_bps"
if __name__=="__main__":main()
