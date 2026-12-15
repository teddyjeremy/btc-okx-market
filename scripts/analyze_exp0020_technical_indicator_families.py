#!/usr/bin/env python3
"""EXP-0020: transparent multi-timeframe conventional technical-indicator screen."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import duckdb
import sys

# Running a script by path puts scripts/ rather than the repository root on sys.path.
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
from scripts.build_exp0014_full_market_time_panel import make_bars

BASE = Path("input/btc_5m_full_market_time_panel.parquet")
SOURCE_ROOT = Path("source-artifact")
OUT = Path("research-output/exp0020-technical-indicator-families")
OUT.mkdir(parents=True, exist_ok=True)
TIMEFRAMES = {60: "1m", 300: "5m", 900: "15m", 3600: "1h", 14400: "4h"}
HORIZONS = (5, 15, 30, 60, 180)
MIN_N = 250
CANDIDATE_VOL_LOW = 16.26924
CANDIDATE_VOL_HIGH = 36.96484
FOUR_HOUR_RETURN_CUTOFF = 32.08946

def safe_div(a, b):
    return a / b.replace(0, np.nan)

def add_indicators(raw, seconds, tf):
    x = raw.sort_values("close_ms").copy()
    x["segment"] = (x.close_ms.diff().fillna(seconds * 1000) != seconds * 1000).cumsum()
    outputs = []
    for _, g0 in x.groupby("segment", sort=False):
        g = g0.copy()
        o = g.open.astype(float); h = g.high.astype(float)
        lo = g.low.astype(float); c = g.close.astype(float)
        prev = c.shift(1)
        volume = pd.to_numeric(g.total_flow, errors="coerce").clip(lower=0)
        volume = volume.where(volume > 0, pd.to_numeric(g.trade_count, errors="coerce").clip(lower=0))
        volume = volume.fillna(0.0)
        p = {}

        # Common EMA trend context and moving-average distances.
        for n in (9, 21, 50, 100, 200):
            ema = c.ewm(span=n, adjust=False, min_periods=n).mean()
            p[f"ema_{n}_dist_bps"] = (c / ema - 1) * 10000
        ema12 = c.ewm(span=12, adjust=False, min_periods=12).mean()
        ema26 = c.ewm(span=26, adjust=False, min_periods=26).mean()
        macd = ema12 - ema26
        macd_sig = macd.ewm(span=9, adjust=False, min_periods=9).mean()
        p["macd_12_26_bps"] = macd / c * 10000
        p["macd_signal_9_bps"] = macd_sig / c * 10000
        p["macd_hist_12_26_9_bps"] = (macd - macd_sig) / c * 10000
        ema8 = c.ewm(span=8, adjust=False, min_periods=8).mean()
        ema21 = c.ewm(span=21, adjust=False, min_periods=21).mean()
        macd_fast = ema8 - ema21
        macd_fast_sig = macd_fast.ewm(span=5, adjust=False, min_periods=5).mean()
        p["macd_8_21_bps"] = macd_fast / c * 10000
        p["macd_hist_8_21_5_bps"] = (macd_fast - macd_fast_sig) / c * 10000

        # RSI with Wilder-style exponential smoothing.
        delta = c.diff()
        for n in (7, 14, 21):
            gain = delta.clip(lower=0).ewm(alpha=1/n, adjust=False, min_periods=n).mean()
            loss = (-delta.clip(upper=0)).ewm(alpha=1/n, adjust=False, min_periods=n).mean()
            rs = safe_div(gain, loss)
            rsi = 100 - 100 / (1 + rs)
            p[f"rsi_{n}"] = rsi

        # True range and ATR.
        tr = pd.concat([(h-lo), (h-prev).abs(), (lo-prev).abs()], axis=1).max(axis=1)
        atrs = {}
        for n in (7, 14, 21):
            atr = tr.ewm(alpha=1/n, adjust=False, min_periods=n).mean()
            atrs[n] = atr
            p[f"atr_{n}_bps"] = atr / c * 10000

        # Directional movement and ADX.
        up = h.diff()
        down = -lo.diff()
        plus_dm = up.where((up > down) & (up > 0), 0.0)
        minus_dm = down.where((down > up) & (down > 0), 0.0)
        tr_w = tr.ewm(alpha=1/14, adjust=False, min_periods=14).mean()
        plus_di = 100 * safe_div(plus_dm.ewm(alpha=1/14, adjust=False, min_periods=14).mean(), tr_w)
        minus_di = 100 * safe_div(minus_dm.ewm(alpha=1/14, adjust=False, min_periods=14).mean(), tr_w)
        dx = 100 * safe_div((plus_di-minus_di).abs(), plus_di+minus_di)
        p["plus_di_14"] = plus_di
        p["minus_di_14"] = minus_di
        p["di_spread_14"] = plus_di - minus_di
        p["adx_14"] = dx.ewm(alpha=1/14, adjust=False, min_periods=14).mean()

        # Stochastic, CCI, Williams %R and rate of change.
        hh14 = h.rolling(14, min_periods=14).max()
        ll14 = lo.rolling(14, min_periods=14).min()
        stoch_k = 100 * safe_div(c-ll14, hh14-ll14)
        p["stoch_k_14"] = stoch_k
        p["stoch_d_3"] = stoch_k.rolling(3, min_periods=3).mean()
        tp = (h+lo+c)/3
        tp_sma = tp.rolling(20, min_periods=20).mean()
        mean_dev = tp.rolling(20, min_periods=20).apply(
            lambda a: np.mean(np.abs(a-a.mean())), raw=True)
        p["cci_20"] = safe_div(tp-tp_sma, 0.015*mean_dev)
        p["williams_r_14"] = -100 * safe_div(hh14-c, hh14-ll14)
        for n in (5, 10, 20):
            p[f"roc_{n}_pct"] = (c/c.shift(n)-1)*100

        # Bollinger Bands and Keltner channels.
        bb_mid = c.rolling(20, min_periods=20).mean()
        bb_sd = c.rolling(20, min_periods=20).std()
        bb_up = bb_mid + 2*bb_sd
        bb_dn = bb_mid - 2*bb_sd
        p["bb_20_2_pct_b"] = safe_div(c-bb_dn, bb_up-bb_dn)
        p["bb_20_2_width_pct"] = safe_div(bb_up-bb_dn, bb_mid)*100
        p["bb_20_2_zscore"] = safe_div(c-bb_mid, bb_sd)
        bb_up25 = bb_mid + 2.5*bb_sd
        bb_dn25 = bb_mid - 2.5*bb_sd
        p["bb_20_2_5_width_pct"] = safe_div(bb_up25-bb_dn25, bb_mid)*100
        kel_mid = c.ewm(span=20, adjust=False, min_periods=20).mean()
        kel_up = kel_mid + 2*atrs[14]
        kel_dn = kel_mid - 2*atrs[14]
        p["keltner_20_2_upper_dist_bps"] = (c/kel_up-1)*10000
        p["keltner_20_2_lower_dist_bps"] = (c/kel_dn-1)*10000
        p["bb_inside_keltner"] = ((bb_up < kel_up) & (bb_dn > kel_dn)).astype(float)
        p["bb_width_over_keltner_width"] = safe_div(bb_up-bb_dn, kel_up-kel_dn)

        # Donchian: breakout uses the previous channel, excluding current bar.
        for n in (20, 55):
            prior_hi = h.shift(1).rolling(n, min_periods=n).max()
            prior_lo = lo.shift(1).rolling(n, min_periods=n).min()
            p[f"donchian_{n}_upper_dist_bps"] = (c/prior_hi-1)*10000
            p[f"donchian_{n}_lower_dist_bps"] = (c/prior_lo-1)*10000
            p[f"donchian_{n}_position"] = safe_div(c-prior_lo, prior_hi-prior_lo)
            p[f"donchian_{n}_breakout_up"] = (c > prior_hi).astype(float)
            p[f"donchian_{n}_breakout_down"] = (c < prior_lo).astype(float)

        # Supertrend (10, 3), with explicit recursive band state.
        atr10 = tr.ewm(alpha=1/10, adjust=False, min_periods=10).mean()
        midhl = (h+lo)/2
        basic_up = (midhl+3*atr10).to_numpy()
        basic_dn = (midhl-3*atr10).to_numpy()
        close_a = c.to_numpy()
        final_up = np.full(len(g), np.nan); final_dn = np.full(len(g), np.nan)
        st_dir = np.full(len(g), np.nan)
        st_line = np.full(len(g), np.nan)
        for i in range(len(g)):
            if not np.isfinite(basic_up[i]) or not np.isfinite(basic_dn[i]):
                continue
            if i == 0 or not np.isfinite(final_up[i-1]):
                final_up[i], final_dn[i], st_dir[i] = basic_up[i], basic_dn[i], 1.0
            else:
                final_up[i] = basic_up[i] if (basic_up[i] < final_up[i-1] or close_a[i-1] > final_up[i-1]) else final_up[i-1]
                final_dn[i] = basic_dn[i] if (basic_dn[i] > final_dn[i-1] or close_a[i-1] < final_dn[i-1]) else final_dn[i-1]
                if st_dir[i-1] > 0:
                    st_dir[i] = -1.0 if close_a[i] < final_dn[i] else 1.0
                else:
                    st_dir[i] = 1.0 if close_a[i] > final_up[i] else -1.0
            st_line[i] = final_dn[i] if st_dir[i] > 0 else final_up[i]
        p["supertrend_10_3_direction"] = st_dir
        p["supertrend_10_3_dist_bps"] = (c-pd.Series(st_line,index=g.index))/c*10000

        # Parabolic SAR (0.02 step, 0.20 maximum acceleration).
        ha = h.to_numpy(); la = lo.to_numpy(); ca = c.to_numpy()
        sar = np.full(len(g), np.nan); sar_dir = np.full(len(g), np.nan)
        if len(g) >= 2:
            bull = ca[1] >= ca[0]
            ep = ha[0] if bull else la[0]
            sar[0] = la[0] if bull else ha[0]
            af = 0.02
            for i in range(1, len(g)):
                candidate = sar[i-1] + af*(ep-sar[i-1])
                if bull:
                    if i >= 2: candidate = min(candidate, la[i-1], la[i-2])
                    else: candidate = min(candidate, la[i-1])
                    if la[i] < candidate:
                        bull = False; candidate = ep; ep = la[i]; af = 0.02
                    elif ha[i] > ep:
                        ep = ha[i]; af = min(0.20, af+0.02)
                else:
                    if i >= 2: candidate = max(candidate, ha[i-1], ha[i-2])
                    else: candidate = max(candidate, ha[i-1])
                    if ha[i] > candidate:
                        bull = True; candidate = ep; ep = ha[i]; af = 0.02
                    elif la[i] < ep:
                        ep = la[i]; af = min(0.20, af+0.02)
                sar[i] = candidate
                sar_dir[i] = 1.0 if bull else -1.0
        p["psar_0_02_0_2_direction"] = sar_dir
        p["psar_0_02_0_2_dist_bps"] = (c-pd.Series(sar,index=g.index))/c*10000

        # Ichimoku: current, causally available conversion/base/cloud values.
        tenkan = (h.rolling(9,min_periods=9).max()+lo.rolling(9,min_periods=9).min())/2
        kijun = (h.rolling(26,min_periods=26).max()+lo.rolling(26,min_periods=26).min())/2
        span_a = (tenkan+kijun)/2
        span_b = (h.rolling(52,min_periods=52).max()+lo.rolling(52,min_periods=52).min())/2
        p["ichimoku_tenkan_dist_bps"] = (c/tenkan-1)*10000
        p["ichimoku_kijun_dist_bps"] = (c/kijun-1)*10000
        p["ichimoku_tenkan_kijun_spread_bps"] = (tenkan/kijun-1)*10000
        p["ichimoku_cloud_a_dist_bps"] = (c/span_a-1)*10000
        p["ichimoku_cloud_b_dist_bps"] = (c/span_b-1)*10000
        p["ichimoku_cloud_direction"] = np.sign(span_a-span_b)

        # Money flow and volume indicators. Volume is reconstructed total trade-flow quantity proxy.
        direction = np.sign(delta).fillna(0)
        obv = (direction*volume).cumsum()
        for n in (20, 50):
            obv_mean = obv.rolling(n,min_periods=n).mean()
            obv_sd = obv.rolling(n,min_periods=n).std()
            p[f"obv_z_{n}"] = safe_div(obv-obv_mean, obv_sd)
            p[f"obv_change_{n}_pct"] = safe_div(obv-obv.shift(n), obv.abs().rolling(n,min_periods=n).mean())*100
        raw_mf = tp*volume
        pos_mf = raw_mf.where(tp.diff()>0,0.0).rolling(14,min_periods=14).sum()
        neg_mf = raw_mf.where(tp.diff()<0,0.0).rolling(14,min_periods=14).sum()
        mfr = safe_div(pos_mf, neg_mf)
        p["mfi_14"] = 100-100/(1+mfr)
        mfm = safe_div((c-lo)-(h-c), h-lo).fillna(0)
        mfv = mfm*volume
        p["chaikin_money_flow_20"] = safe_div(mfv.rolling(20,min_periods=20).sum(), volume.rolling(20,min_periods=20).sum())
        for n in (12, 24, 48):
            vwap = safe_div((tp*volume).rolling(n,min_periods=n).sum(), volume.rolling(n,min_periods=n).sum())
            p[f"rolling_vwap_{n}_dist_bps"] = (c/vwap-1)*10000
        # UTC-day anchored VWAP is causal: cumulative values only include bars already closed.
        utc_day = pd.to_datetime(g.close_ms,unit="ms",utc=True).dt.floor("D")
        day_num = pd.Series(utc_day.to_numpy(),index=g.index)
        cum_pv = (tp*volume).groupby(day_num).cumsum()
        cum_v = volume.groupby(day_num).cumsum()
        day_vwap = safe_div(cum_pv,cum_v)
        p["utc_day_vwap_dist_bps"] = (c/day_vwap-1)*10000

        # Price structure: previous completed UTC day/week levels and classic floor pivots.
        day = pd.to_datetime(g.close_ms,unit="ms",utc=True).dt.strftime("%Y-%m-%d")
        daily = pd.DataFrame({"day":day.to_numpy(),"high":ha,"low":la,"close":ca}).groupby("day").agg(
            prev_high=("high","max"),prev_low=("low","min"),prev_close=("close","last"))
        daily = daily.shift(1)
        for col in ("prev_high","prev_low","prev_close"):
            mapped = pd.Series(day.to_numpy(),index=g.index).map(daily[col])
            p[f"prior_day_{col.replace('prev_','')}_dist_bps"] = (c/mapped-1)*10000
        ph = pd.Series(day.to_numpy(),index=g.index).map(daily.prev_high)
        pl = pd.Series(day.to_numpy(),index=g.index).map(daily.prev_low)
        pc = pd.Series(day.to_numpy(),index=g.index).map(daily.prev_close)
        pivot = (ph+pl+pc)/3
        p["prior_day_pivot_dist_bps"] = (c/pivot-1)*10000
        p["prior_day_r1_dist_bps"] = (c/(2*pivot-pl)-1)*10000
        p["prior_day_s1_dist_bps"] = (c/(2*pivot-ph)-1)*10000
        week = pd.to_datetime(g.close_ms,unit="ms",utc=True).dt.strftime("%G-%V")
        weekly = pd.DataFrame({"week":week.to_numpy(),"high":ha,"low":la,"close":ca}).groupby("week").agg(
            prev_high=("high","max"),prev_low=("low","min"),prev_close=("close","last")).shift(1)
        for col in ("prev_high","prev_low","prev_close"):
            mapped = pd.Series(week.to_numpy(),index=g.index).map(weekly[col])
            p[f"prior_week_{col.replace('prev_','')}_dist_bps"] = (c/mapped-1)*10000

        # Round-number magnets as normalized distances, not predicted stop locations.
        for step in (100.0,500.0,1000.0):
            nearest = np.round(c/step)*step
            p[f"round_{int(step)}_dist_bps"] = (c/nearest-1)*10000

        # Standardized candle / volume context.
        for n in (20, 50):
            vmean = volume.rolling(n,min_periods=n).mean()
            vsd = volume.rolling(n,min_periods=n).std()
            p[f"volume_proxy_z_{n}"] = safe_div(volume-vmean,vsd)
        out = pd.DataFrame({f"ti_{tf}_{k}":v for k,v in p.items()},index=g.index)
        out["close_ms"] = g.close_ms.to_numpy()
        out[f"ti_{tf}_bar_age_min"] = 0.0
        outputs.append(out)
    return pd.concat(outputs,ignore_index=True).sort_values("close_ms")

def screen(panel, feature_cols):
    panel = panel.copy()
    dt = pd.to_datetime(panel.close_ms,unit="ms",utc=True)
    panel["split"] = np.where(dt < pd.Timestamp("2026-10-21",tz="UTC"),
        "development_oct01_20","later_period_previously_inspected_oct21_31")
    rows = []
    for horizon in HORIZONS:
        for side in ("long","short"):
            target = f"{side}_exec_plus_2bps_stress_{horizon}m_bps"
            y_all = panel[target]
            for split, g in panel.groupby("split",sort=False):
                y = g[target]
                for feature in feature_cols:
                    x = g[feature]
                    mask = x.notna() & y.notna() & np.isfinite(x) & np.isfinite(y)
                    n = int(mask.sum())
                    if n < MIN_N:
                        continue
                    xx, yy = x[mask], y[mask]
                    q = pd.qcut(xx.rank(method="first"),4,labels=False)+1
                    means = yy.groupby(q,observed=True).mean()
                    medians = yy.groupby(q,observed=True).median()
                    rows.append({
                        "feature":feature,"timeframe":feature.split("_")[1],
                        "family":feature.split("_",3)[2] if len(feature.split("_",3))>2 else "other",
                        "horizon_min":horizon,"side":side,"split":split,"n":n,
                        "unique_values":int(xx.nunique()),"active_dates":int(pd.to_datetime(g.loc[mask,"close_ms"],unit="ms",utc=True).dt.floor("D").nunique()),
                        "spearman_rho":float(xx.corr(yy,method="spearman")),
                        "mean_net_bps":float(yy.mean()),"median_net_bps":float(yy.median()),
                        "win_rate_pct":float((yy>0).mean()*100),
                        "q1_mean_bps":float(means.get(1,np.nan)),"q2_mean_bps":float(means.get(2,np.nan)),
                        "q3_mean_bps":float(means.get(3,np.nan)),"q4_mean_bps":float(means.get(4,np.nan)),
                        "q1_median_bps":float(medians.get(1,np.nan)),"q4_median_bps":float(medians.get(4,np.nan)),
                        "q4_minus_q1_mean_bps":float(means.get(4,np.nan)-means.get(1,np.nan))
                    })
    res = pd.DataFrame(rows)
    res.to_csv(OUT/"technical_indicator_marketwide_screen.csv",index=False)
    # A compact lead list ranks absolute relationships but keeps both chronological splits visible.
    if not res.empty:
        ranked = res.assign(abs_rho=res.spearman_rho.abs(),abs_gradient=res.q4_minus_q1_mean_bps.abs())
        ranked.sort_values(["horizon_min","side","split","abs_rho"],ascending=[True,True,True,False]).groupby(
            ["horizon_min","side","split"],sort=False).head(60).to_csv(OUT/"top_indicator_leads_by_split.csv",index=False)
    # Frozen-condition ablation: thresholds from EXP-0017/18; indicator median is development-only.
    candidate = panel["5m_realized_vol_12_bars_bps"].between(CANDIDATE_VOL_LOW,CANDIDATE_VOL_HIGH) & (
        panel["5m_ret_48_bars_bps"] > FOUR_HOUR_RETURN_CUTOFF)
    fourhour = panel["5m_ret_48_bars_bps"] > FOUR_HOUR_RETURN_CUTOFF
    target = panel["short_exec_plus_2bps_stress_60m_bps"]
    cond_rows=[]
    for feature in feature_cols:
        dev = panel["split"].eq("development_oct01_20")
        threshold = panel.loc[dev,feature].median()
        if not np.isfinite(threshold):
            continue
        for rule_name, rule_mask in (("candidate_mid_vol_4h_up",candidate),("four_hour_up_only",fourhour)):
            for split in ("development_oct01_20","later_period_previously_inspected_oct21_31"):
                base = rule_mask & panel["split"].eq(split) & panel[feature].notna() & target.notna()
                for bucket, bmask in (("below_dev_median",panel[feature] <= threshold),("above_dev_median",panel[feature] > threshold)):
                    m = base & bmask
                    n = int(m.sum())
                    if n < 8:
                        continue
                    vals=target[m]
                    cond_rows.append({"feature":feature,"rule":rule_name,"split":split,"indicator_bucket":bucket,
                        "development_median_threshold":float(threshold),"n":n,
                        "active_dates":int(pd.to_datetime(panel.loc[m,"close_ms"],unit="ms",utc=True).dt.floor("D").nunique()),
                        "mean_net_bps":float(vals.mean()),"median_net_bps":float(vals.median()),
                        "win_rate_pct":float((vals>0).mean()*100)})
    cond=pd.DataFrame(cond_rows)
    cond.to_csv(OUT/"candidate_conditioned_indicator_ablation.csv",index=False)
    # Baseline support table for the two frozen short states.
    base_rows=[]
    for rule_name, mask in (("candidate_mid_vol_4h_up",candidate),("four_hour_up_only",fourhour)):
        for split in ("development_oct01_20","later_period_previously_inspected_oct21_31"):
            m=mask & panel["split"].eq(split) & target.notna()
            v=target[m]
            base_rows.append({"rule":rule_name,"split":split,"n":len(v),
                "active_dates":int(pd.to_datetime(panel.loc[m,"close_ms"],unit="ms",utc=True).dt.floor("D").nunique()),
                "mean_net_bps":float(v.mean()) if len(v) else None,
                "median_net_bps":float(v.median()) if len(v) else None,
                "win_rate_pct":float((v>0).mean()*100) if len(v) else None})
    pd.DataFrame(base_rows).to_csv(OUT/"frozen_short_state_baselines.csv",index=False)
    return res,cond

def main():
    if not BASE.exists():
        raise FileNotFoundError(BASE)
    q3_files=list(SOURCE_ROOT.rglob("q3_joined.parquet"))
    if not q3_files:
        raise FileNotFoundError("q3_joined.parquet not found under source-artifact/")
    source=str(q3_files[0].resolve()).replace("'","''")
    panel=pd.read_parquet(BASE).sort_values("close_ms")
    con=duckdb.connect()
    con.execute("SET memory_limit='5GB'")
    con.execute("SET threads=2")
    features=[]
    for seconds,tf in TIMEFRAMES.items():
        print("BUILD_INDICATORS",tf,flush=True)
        raw=make_bars(con,source,seconds,tf)
        print("COMPLETE_BARS",tf,len(raw),flush=True)
        ind=add_indicators(raw,seconds,tf)
        if tf=="5m":
            panel=panel.merge(ind,on="close_ms",how="left",validate="one_to_one")
        else:
            age_col=f"ti_{tf}_bar_age_min"
            ind=ind.rename(columns={"close_ms":f"ti_{tf}_source_close_ms"})
            panel= pd.merge_asof(panel.sort_values("close_ms"),
                ind.sort_values(f"ti_{tf}_source_close_ms"),
                left_on="close_ms",right_on=f"ti_{tf}_source_close_ms",
                direction="backward",allow_exact_matches=True)
            panel[age_col]=(panel.close_ms-panel[f"ti_{tf}_source_close_ms"])/60000
        features.extend([c for c in panel.columns if c.startswith(f"ti_{tf}_") and not c.endswith("_source_close_ms") and not c.endswith("_bar_age_min") and c not in features])
    panel.to_parquet(OUT/"btc_5m_panel_with_technical_indicators.parquet",index=False,compression="zstd")
    res,cond=screen(panel,features)
    meta={
        "experiment":"EXP-0020 conventional technical indicator family screen",
        "base_panel_rows":len(panel),"indicator_feature_count":len(features),
        "marketwide_screen_rows":len(res),"conditional_ablation_rows":len(cond),
        "timeframes":list(TIMEFRAMES.values()),"horizons_min":list(HORIZONS),
        "indicator_features":features,
        "base_panel":"EXP-0014 5m full-market panel; October 1-31 UTC; known trade coverage ends Oct31 15:59:59.878",
        "bar_rule":"Only complete contiguous bars; rolling calculations reset after any gap.",
        "causal_rule":"1m/15m/1h/4h indicator state backward-as-of joined from the latest fully closed bar at or before each 5m decision close; source-bar age retained.",
        "volume_semantics":"Volume-derived indicators use reconstructed aggregate total trade-flow quantity as a proxy; not an independently sourced native candle volume series.",
        "outcomes":"EXP-0014 spread-crossing approximation plus 2bps stress; fees, funding cashflows and depth-aware execution costs excluded.",
        "split":"Oct1-20 development; Oct21-31 previously inspected and not pristine holdout.",
        "candidate_thresholds_frozen":{"1h_realized_vol_bps_low":CANDIDATE_VOL_LOW,"1h_realized_vol_bps_high":CANDIDATE_VOL_HIGH,"4h_return_bps_min":FOUR_HOUR_RETURN_CUTOFF},
        "limitations":["One month, one venue, high multiple-testing risk, overlapping forward outcomes.",
            "Higher-timeframe features repeat across 5m rows; unique-value counts and active dates are retained.",
            "No volume-profile POC/value-area nodes are inferred from candle bars; tick-level trade reconstruction is required.",
            "Indicator correlations are discovery evidence, not causation or proof of an edge.",
            "No indicator or combination is promoted."]
    }
    (OUT/"metadata.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps({k:v for k,v in meta.items() if k!="indicator_features"},indent=2),flush=True)
    print("FROZEN_STATE_BASELINES")
    print(pd.read_csv(OUT/"frozen_short_state_baselines.csv").to_string(index=False),flush=True)

if __name__=="__main__":
    main()
