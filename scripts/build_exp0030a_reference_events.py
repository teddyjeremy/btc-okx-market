#!/usr/bin/env python3
"""Causal EXP-0030A reference-level and indicator-footprint event catalogue."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

PANEL=Path("input/btc_5m_full_market_time_panel.parquet")
PROFILES=Path("input/volume_profile_features.csv")
OUT=Path("research-output/exp0030a-reference-events")
LEFT=3
RIGHT=3
REPEAT=12

def contiguous_segments(ts, interval_ms=300000):
    return (ts.diff().fillna(interval_ms)!=interval_ms).cumsum()

def price_event_flags(prev_close, high, low, close, level, tolerance):
    if not np.isfinite(level) or not np.isfinite(tolerance) or tolerance<0: return {}
    return {"touch":bool(low<=level+tolerance and high>=level-tolerance),
      "cross_up":bool(prev_close<=level and close>level+tolerance),
      "cross_down":bool(prev_close>=level and close<level-tolerance),
      "failed_up":bool(high>level+tolerance and close<=level),
      "failed_down":bool(low<level-tolerance and close>=level)}

def confirmed_pivots(high,low,left=3,right=3):
    h=np.asarray(high,dtype=float); l=np.asarray(low,dtype=float)
    ph=np.full(len(h),np.nan); pl=np.full(len(l),np.nan)
    for i in range(left+right,len(h)):
        j=i-right; hw=h[j-left:j+right+1]; lw=l[j-left:j+right+1]
        if np.isfinite(h[j]) and h[j]==np.nanmax(hw) and np.sum(hw==h[j])==1: ph[i]=h[j]
        if np.isfinite(l[j]) and l[j]==np.nanmin(lw) and np.sum(lw==l[j])==1: pl[i]=l[j]
    return pd.Series(ph).ffill().to_numpy(),pd.Series(pl).ffill().to_numpy()

def add_causal_references(panel):
    x=panel.sort_values("close_ms").copy().reset_index(drop=True)
    x["dt"]=pd.to_datetime(x.close_ms,unit="ms",utc=True)
    x["utc_date"]=pd.to_datetime(x.close_ms-300000,unit="ms",utc=True).dt.strftime("%Y-%m-%d")
    x["segment"]=contiguous_segments(x.close_ms.astype("int64"))
    for _,idx in x.groupby("segment",sort=False).groups.items():
        g=x.loc[idx]; c=g.close.astype(float); h=g.high.astype(float); l=g.low.astype(float); prev=c.shift(1); d=c.diff()
        ema={n:c.ewm(span=n,adjust=False,min_periods=n).mean() for n in (20,50,200)}
        gain=d.clip(lower=0).rolling(14,min_periods=14).mean()
        loss=(-d.clip(upper=0)).rolling(14,min_periods=14).mean()
        rsi=100-100/(1+gain/loss.replace(0,np.nan))
        macd=c.ewm(span=12,adjust=False,min_periods=12).mean()-c.ewm(span=26,adjust=False,min_periods=26).mean()
        sig=macd.ewm(span=9,adjust=False,min_periods=9).mean()
        mid=c.rolling(20,min_periods=20).mean(); sd=c.rolling(20,min_periods=20).std()
        tr=pd.concat([(h-l),(h-prev).abs(),(l-prev).abs()],axis=1).max(axis=1)
        atr=tr.rolling(14,min_periods=14).mean()
        lo14=l.rolling(14,min_periods=14).min(); hi14=h.rolling(14,min_periods=14).max()
        stoch_raw=100*(c-lo14)/(hi14-lo14).replace(0,np.nan)
        stoch=stoch_raw.rolling(3,min_periods=3).mean()
        stoch_d=stoch.rolling(3,min_periods=3).mean()
        values={"ema20":ema[20],"ema50":ema[50],"ema200":ema[200],"rsi14":rsi,
          "macd":macd,"macd_signal":sig,"macd_hist":macd-sig,
          "bb_upper":mid+2*sd,"bb_mid":mid,"bb_lower":mid-2*sd,"atr14":atr,"stoch_k14_3":stoch,"stoch_d14_3_3":stoch_d}
        ph,pl=confirmed_pivots(h.to_numpy(),l.to_numpy(),LEFT,RIGHT)
        values["confirmed_pivot_high"]=pd.Series(ph,index=idx)
        values["confirmed_pivot_low"]=pd.Series(pl,index=idx)
        for name,val in values.items(): x.loc[idx,name]=np.asarray(val)
    daily=x.groupby("utc_date").agg(day_high=("high","max"),day_low=("low","min"),n=("close_ms","size"))
    daily["prev_day_high"]=daily.day_high.shift(1).where(daily.n.shift(1)==288)
    daily["prev_day_low"]=daily.day_low.shift(1).where(daily.n.shift(1)==288)
    x=x.join(daily[["prev_day_high","prev_day_low"]],on="utc_date")
    volcol=next((c for c in ("total_flow","trade_volume","volume") if c in x.columns),None)
    if volcol:
        v=pd.to_numeric(x[volcol],errors="coerce").clip(lower=0)
        typ=(x.high.astype(float)+x.low.astype(float)+x.close.astype(float))/3
        x["_pv"]=typ*v
        den=v.groupby(x.utc_date).cumsum().replace(0,np.nan)
        x["session_vwap"]=x.groupby("utc_date")["_pv"].cumsum()/den
        x=x.drop(columns="_pv")
    spread=pd.to_numeric(x.get("spread_bps",pd.Series(0,index=x.index)),errors="coerce").fillna(0)
    x["tolerance_price"]=np.maximum(pd.to_numeric(x.atr14,errors="coerce")*.10,x.close.astype(float)*spread/20000)
    return x

def build_events(x):
    refs=["ema20","ema50","ema200","bb_upper","bb_mid","bb_lower","session_vwap",
      "prev_day_high","prev_day_low","confirmed_pivot_high","confirmed_pivot_low"]
    for c in ("vp_1h_normal_poc_price","vp_1h_normal_vah_price","vp_1h_normal_val_price",
      "vp_4h_normal_poc_price","vp_4h_normal_vah_price","vp_4h_normal_val_price",
      "vp_24h_normal_poc_price","vp_24h_normal_vah_price","vp_24h_normal_val_price"):
        if c in x: refs.append(c)
    rows=[]
    for i,r in x.iterrows():
        if i==0 or r.segment!=x.iloc[i-1].segment: continue
        prev=float(x.iloc[i-1].close); hi=float(r.high); lo=float(r.low); close=float(r.close)
        tol=float(r.tolerance_price) if pd.notna(r.tolerance_price) else 0.
        for ref in refs:
            if ref not in x: continue
            level=r.get(ref,np.nan)
            if pd.isna(level): continue
            level=float(level); flags=price_event_flags(prev,hi,lo,close,level,tol)
            prior=x.iloc[max(0,i-REPEAT):i]
            pl=pd.to_numeric(prior[ref],errors="coerce")
            touches=((prior.low.astype(float)<=pl+tol)&(prior.high.astype(float)>=pl-tol)).fillna(False).sum()
            common={"close_ms":int(r.close_ms),"reference":ref,"level":level,
              "distance_bps":(close/level-1)*10000,"prior_touches_12":int(touches),
              "is_repeated_test":bool(touches>=1),"tolerance_price":tol}
            if flags.get("touch"):
                rows.append({**common,"event":"touch","direction":"long" if close>=level else "short"})
            for key,direction in (("cross_up","long"),("cross_down","short"),("failed_up","short"),("failed_down","long")):
                if flags.get(key): rows.append({**common,"event":key,"direction":direction})
        for col,thresholds in (("rsi14",(30,50,70)),("stoch_k14_3",(20,50,80)),("stoch_d14_3_3",(20,50,80))):
            cur=r.get(col,np.nan); old=x.iloc[i-1].get(col,np.nan)
            if pd.isna(cur) or pd.isna(old): continue
            for threshold in thresholds:
                direction="cross_up" if old<=threshold<cur else "cross_down" if old>=threshold>cur else None
                if direction:
                    rows.append({"close_ms":int(r.close_ms),"reference":f"{col}:{threshold}",
                      "event":"indicator_"+direction,"direction":"long" if direction=="cross_up" else "short",
                      "level":float(threshold),"distance_bps":np.nan,"prior_touches_12":0,
                      "is_repeated_test":False,"tolerance_price":np.nan})
        for col,name in (("macd","macd_zero"),("macd_hist","macd_signal_cross")):
            cur=r.get(col,np.nan); old=x.iloc[i-1].get(col,np.nan)
            if pd.notna(cur) and pd.notna(old) and ((old<=0<cur) or (old>=0>cur)):
                rows.append({"close_ms":int(r.close_ms),"reference":name,"event":"indicator_cross",
                  "direction":"long" if cur>old else "short","level":0.,"distance_bps":np.nan,
                  "prior_touches_12":0,"is_repeated_test":False,"tolerance_price":np.nan})
    ev=pd.DataFrame(rows)
    if ev.empty: return ev
    ev=ev.drop_duplicates(["close_ms","reference","event","direction"]).sort_values(["close_ms","reference","event"])
    outcomes=[c for c in x if c.startswith(("long_exec_mid_net_","short_exec_mid_net_","long_exec_plus_2bps_stress_",
      "short_exec_plus_2bps_stress_","long_mfe_","short_mfe_","long_mae_","short_mae_","forward_path_valid_"))]
    context=["close_ms","close","open","high","low","spread_bps","total_flow","signed_flow",
      "oi_1h_oi_contracts","oi_1d_oi_contracts","ls_accounts_1h_long_short_account_ratio",
      "top_positions_1h_top_trader_long_short_position_ratio"]
    keep=[c for c in context+outcomes if c in x]
    ev=ev.merge(x[keep],on="close_ms",how="left",validate="many_to_one")
    ev["outcome_fields_are_forward_only"]=True
    return ev

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    if not PANEL.exists(): raise FileNotFoundError(PANEL)
    x=pd.read_parquet(PANEL)
    required={"close_ms","open","high","low","close"}
    if not required.issubset(x.columns): raise ValueError(f"Unexpected panel schema: {list(x.columns)}")
    x["close_ms"]=pd.to_numeric(x.close_ms,errors="raise").astype("int64")
    x=x.sort_values("close_ms").reset_index(drop=True)
    if x.close_ms.duplicated().any(): raise ValueError("Duplicate panel close_ms")
    profile={"status":"not_present"}
    if PROFILES.exists():
        p=pd.read_csv(PROFILES)
        if "close_ms" not in p or p.close_ms.duplicated().any(): raise ValueError("Profile timestamps invalid")
        x=x.merge(p,on="close_ms",how="left",validate="one_to_one",suffixes=("","_profile"))
        profile={"status":"joined","rows":len(p),"columns":len(p.columns)}
    x=add_causal_references(x); ev=build_events(x)
    ev.to_parquet(OUT/"reference_events.parquet",index=False); ev.to_csv(OUT/"reference_events.csv",index=False)
    meta={"panel_rows":len(x),"first_utc":str(pd.to_datetime(x.close_ms.min(),unit="ms",utc=True)),
      "last_utc":str(pd.to_datetime(x.close_ms.max(),unit="ms",utc=True)),
      "duplicate_timestamps":int(x.close_ms.duplicated().sum()),"gap_count":int((x.close_ms.diff().dropna()!=300000).sum()),
      "profile":profile,"event_rows":len(ev),
      "event_counts":ev.groupby(["reference","event","direction"]).size().reset_index(name="n").to_dict("records") if len(ev) else [],
      "indicator_reference_set":["EMA20","EMA50","EMA200","RSI14 30/50/70","MACD 12/26/9","Stochastic 14/3/3 K and D 20/50/80","Bollinger 20,2","ATR14"],
      "pivot_confirmation":"3 left + 3 right bars; level exposed only when right bars have closed",
      "previous_day_levels":"Only use prior UTC day if it contains all 288 five-minute bars",
      "profile_cutoff":"EXP-0023B rolling profiles use completed minutes strictly before the 5m close",
      "forward_outcomes":"attached after event construction; never used as event inputs",
      "caveats":["No public-data claim of participant identity or institutional intent.",
        "Touches are not fills. Indicator levels are research references, not proposed strategy indicators.",
        "October 31 final eight hours are absent in source data, not zero activity."]}
    (OUT/"coverage_and_counts.json").write_text(json.dumps(meta,indent=2,default=str))
    (OUT/"methodology.md").write_text("# EXP-0030A causal event catalogue\n\nReferences: EMA20/50/200; RSI14 30/50/70; MACD zero and signal crosses; Stochastic 20/50/80; Bollinger(20,2); ATR14; UTC session VWAP; previous completed UTC-day high/low; confirmed 3-left/3-right pivots; causal 1h/4h/24h POC/VAH/VAL when profile input exists.\n\nEvents: touch, close-through, failed break/re-entry, repeated test and indicator threshold/line cross. Rolling features restart at gaps. Outcomes are appended only after labels are fixed. This catalogue is descriptive, not a strategy or evidence of institutional intent.\n")
    print(json.dumps(meta,indent=2,default=str),flush=True)

if __name__=="__main__": main()
