#!/usr/bin/env python3
"""EXP-0023 streaming trade-print volume profiles with causal 5m joins."""
from __future__ import annotations
import csv, io, json, os, zipfile
from collections import deque
from copy import deepcopy
from datetime import datetime, timezone, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from huggingface_hub import hf_hub_download

PANEL = Path("input/base_5m_panel.parquet")
OUT = Path("research-output/exp0023-volume-profile")
HF_REPO = "ndeda/btc-okx-market-data"
TRADE_ZIP = "raw/okx/trades/2026/10/BTC-USDT-SWAP-trades-2026-10.zip"
START_MS = int(pd.Timestamp("2026-10-01T00:00:00Z").value // 1_000_000)
END_MS = int(pd.Timestamp("2026-11-01T00:00:00Z").value // 1_000_000)
WINDOWS = {"1h": 60, "4h": 240, "24h": 1440}
SOURCES = ("normal", "rpi", "all")
HORIZONS = (5, 15, 30, 60, 180)
SPLIT_MS = int(pd.Timestamp("2026-10-21T00:00:00Z").value // 1_000_000)


def hist_apply(dst, src, sign=1.0):
    for price, vals in src.items():
        cur = dst.get(price)
        if cur is None:
            if sign < 0:
                continue
            cur = [0.0, 0.0, 0.0]
            dst[price] = cur
        cur[0] += sign * vals[0]
        cur[1] += sign * vals[1]
        cur[2] += sign * vals[2]
        if cur[0] <= 1e-10:
            dst.pop(price, None)


def copy_session(state):
    return {
        "hist": {k: {p: v.copy() for p, v in state["hist"][k].items()} for k in SOURCES},
        "rpi_qty": state["rpi_qty"],
        "minutes": state["minutes"],
        "date": state["date"],
    }


def profile_features(hist, close_price, prefix, coverage_minutes, required_minutes, valid):
    base = {
        f"{prefix}_coverage_minutes": int(coverage_minutes),
        f"{prefix}_required_minutes": int(required_minutes),
        f"{prefix}_valid": bool(valid),
    }
    names = ["poc_price", "vah_price", "val_price", "poc_distance_bps",
             "vah_distance_bps", "val_distance_bps", "value_location",
             "value_area_width_bps", "value_area_share", "poc_share",
             "total_qty_native", "buy_qty_native", "sell_qty_native",
             "delta_qty_native", "delta_ratio", "profile_hhi", "profile_skew",
             "active_price_levels", "nearest_hvn_price", "nearest_lvn_price",
             "nearest_hvn_distance_bps", "nearest_lvn_distance_bps"]
    if not valid or not hist or not np.isfinite(close_price) or close_price <= 0:
        base.update({f"{prefix}_{n}": np.nan for n in names})
        return base

    prices = np.array(sorted(hist.keys()), dtype=float)
    qty = np.array([hist[p][0] for p in prices], dtype=float)
    buy = np.array([hist[p][1] for p in prices], dtype=float)
    sell = np.array([hist[p][2] for p in prices], dtype=float)
    total = float(qty.sum())
    if total <= 0:
        base.update({f"{prefix}_{n}": np.nan for n in names})
        return base

    # Deterministic POC: max volume; numpy's first occurrence selects the lower price on ties.
    poc_i = int(np.argmax(qty))
    poc = float(prices[poc_i])
    target = total * 0.70
    left = right = poc_i
    included = float(qty[poc_i])
    while included < target and (left > 0 or right < len(prices) - 1):
        lv = qty[left - 1] if left > 0 else -1.0
        rv = qty[right + 1] if right < len(prices) - 1 else -1.0
        if lv > rv:
            left -= 1
            included += float(qty[left])
        elif rv > lv:
            right += 1
            included += float(qty[right])
        else:
            if left > 0:
                left -= 1
                included += float(qty[left])
            if right < len(prices) - 1 and included < target:
                right += 1
                included += float(qty[right])
    val, vah = float(prices[left]), float(prices[right])
    mean_price = float(np.average(prices, weights=qty))
    variance = float(np.average((prices - mean_price) ** 2, weights=qty))
    sd = np.sqrt(max(variance, 0.0))
    skew = float(np.average(((prices - mean_price) / sd) ** 3, weights=qty)) if sd > 0 else 0.0
    delta = float(buy.sum() - sell.sum())
    side_total = float(buy.sum() + sell.sum())
    hhi = float(np.sum((qty / total) ** 2))

    smooth = np.convolve(qty, np.array([0.25, 0.50, 0.25]), mode="same") if len(qty) >= 3 else qty.copy()
    peaks = [i for i in range(1, len(qty)-1)
             if smooth[i] >= smooth[i-1] and smooth[i] >= smooth[i+1]
             and smooth[i] >= np.quantile(smooth, .75)]
    troughs = [i for i in range(1, len(qty)-1)
               if smooth[i] <= smooth[i-1] and smooth[i] <= smooth[i+1]
               and smooth[i] <= np.quantile(smooth, .25)]
    if not peaks:
        peaks = [poc_i]
    hvn_i = min(peaks, key=lambda i: abs(prices[i] - close_price))
    lvn_i = min(troughs, key=lambda i: abs(prices[i] - close_price)) if troughs else None
    width_bps = (vah / val - 1) * 10000 if val > 0 else np.nan
    loc = (close_price - val) / (vah - val) if vah > val else np.nan

    values = {
        "poc_price": poc, "vah_price": vah, "val_price": val,
        "poc_distance_bps": (close_price / poc - 1) * 10000,
        "vah_distance_bps": (close_price / vah - 1) * 10000,
        "val_distance_bps": (close_price / val - 1) * 10000,
        "value_location": loc, "value_area_width_bps": width_bps,
        "value_area_share": included / total, "poc_share": float(qty[poc_i] / total),
        "total_qty_native": total, "buy_qty_native": float(buy.sum()),
        "sell_qty_native": float(sell.sum()), "delta_qty_native": delta,
        "delta_ratio": delta / side_total if side_total else np.nan,
        "profile_hhi": hhi, "profile_skew": skew,
        "active_price_levels": int(len(prices)),
        "nearest_hvn_price": float(prices[hvn_i]),
        "nearest_lvn_price": float(prices[lvn_i]) if lvn_i is not None else np.nan,
        "nearest_hvn_distance_bps": (close_price / prices[hvn_i] - 1) * 10000,
        "nearest_lvn_distance_bps": (close_price / prices[lvn_i] - 1) * 10000 if lvn_i is not None else np.nan,
    }
    base.update({f"{prefix}_{k}": v for k, v in values.items()})
    return base


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if not PANEL.exists():
        raise FileNotFoundError(PANEL)
    panel = pd.read_parquet(PANEL)
    required = {"close_ms", "close", "high", "low", "spread_bps"}
    missing = sorted(required - set(panel.columns))
    if missing:
        raise ValueError(f"Base panel missing required columns: {missing}")
    panel = panel.sort_values("close_ms").reset_index(drop=True)
    closes = panel.close_ms.astype("int64").to_numpy()
    close_prices = panel.close.astype(float).to_numpy()
    if not len(closes):
        raise ValueError("Empty 5m base panel")

    archive = hf_hub_download(repo_id=HF_REPO, repo_type="dataset", filename=TRADE_ZIP,
                              cache_dir="hf-cache", token=os.getenv("HF_TOKEN") or None)
    with zipfile.ZipFile(archive) as z:
        csv_members = [n for n in z.namelist() if n.lower().endswith(".csv")]
        if len(csv_members) != 1:
            raise ValueError(f"Expected one CSV member, found {csv_members}")
        member = csv_members[0]
        member_uncompressed_bytes = z.getinfo(member).file_size
        raw = z.open(member)
        text = io.TextIOWrapper(raw, encoding="utf-8", newline="")
        reader = csv.DictReader(text)
        expected_cols = ["instrument_name", "trade_id", "side", "price", "size", "created_time", "source"]
        if reader.fieldnames != expected_cols:
            raise ValueError(f"Unexpected trade CSV columns: {reader.fieldnames}")

        window_state = {}
        for name, mins in WINDOWS.items():
            window_state[name] = {
                "minutes": mins, "queue": deque(),
                "hist": {src: {} for src in SOURCES},
                "rpi_qty": 0.0, "all_qty": 0.0,
            }
        session = {"date": None, "minutes": 0, "rpi_qty": 0.0,
                   "hist": {src: {} for src in SOURCES}}
        previous_day = None
        minute_normal, minute_rpi, minute_all = {}, {}, {}
        minute_rpi_qty = 0.0
        minute_start = None
        last_finalized = None
        first_trade_ms = None
        last_trade_ms = None
        previous_ts = -1
        previous_trade_id = None
        total_rows = in_window_rows = pre_window_rows = post_window_rows = 0
        invalid_rows = out_of_order = adjacent_duplicate_ids = unknown_sides = unknown_sources = 0
        source_rows, source_qty = {}, {}
        output_rows = []
        close_i = 0

        def roll_session(day):
            nonlocal previous_day, session
            if session["date"] is None:
                session["date"] = day
            elif session["date"] != day:
                previous_day = copy_session(session)
                session = {"date": day, "minutes": 0, "rpi_qty": 0.0,
                           "hist": {src: {} for src in SOURCES}}

        def finalize_minute(mstart, normal, rpi, all_src, rpi_qty):
            nonlocal last_finalized, session
            day = pd.to_datetime(mstart, unit="ms", utc=True).strftime("%Y-%m-%d")
            roll_session(day)
            session["minutes"] += 1
            session["rpi_qty"] += rpi_qty
            hist_apply(session["hist"]["normal"], normal)
            hist_apply(session["hist"]["rpi"], rpi)
            hist_apply(session["hist"]["all"], all_src)
            end_ms = mstart + 60_000
            for state in window_state.values():
                item = (mstart, normal, rpi, all_src, rpi_qty)
                state["queue"].append(item)
                hist_apply(state["hist"]["normal"], normal)
                hist_apply(state["hist"]["rpi"], rpi)
                hist_apply(state["hist"]["all"], all_src)
                state["rpi_qty"] += rpi_qty
                state["all_qty"] += sum(v[0] for v in all_src.values())
                threshold = end_ms - state["minutes"] * 60_000
                while state["queue"] and state["queue"][0][0] < threshold:
                    old = state["queue"].popleft()
                    _, on, orpi, oa, orpiq = old
                    hist_apply(state["hist"]["normal"], on, -1)
                    hist_apply(state["hist"]["rpi"], orpi, -1)
                    hist_apply(state["hist"]["all"], oa, -1)
                    state["rpi_qty"] -= orpiq
                    state["all_qty"] -= sum(v[0] for v in oa.values())
            last_finalized = mstart

        def emit_one_close(idx):
            c = int(closes[idx])
            day = pd.to_datetime(c, unit="ms", utc=True).strftime("%Y-%m-%d")
            roll_session(day)
            row = {"close_ms": c, "close": float(close_prices[idx])}
            for name, state in window_state.items():
                required_mins = state["minutes"]
                coverage = len(state["queue"])
                full = (coverage >= required_mins and c - required_mins * 60_000 >= first_trade_ms // 60_000 * 60_000
                        and c <= (last_trade_ms // 60_000 + 1) * 60_000)
                for src in SOURCES:
                    prefix = f"vp_{name}_{src}"
                    row.update(profile_features(state["hist"][src], close_prices[idx], prefix,
                                                coverage, required_mins, full))
                all_qty = state["all_qty"]
                row[f"vp_{name}_rpi_qty_share"] = state["rpi_qty"] / all_qty if all_qty > 0 else np.nan

            session_start = int(pd.Timestamp(day, tz="UTC").value // 1_000_000)
            elapsed = max(0, int((c - session_start) // 60_000))
            session_full = (session["date"] == day and session["minutes"] >= elapsed
                            and session_start >= first_trade_ms // 60_000 * 60_000
                            and c <= (last_trade_ms // 60_000 + 1) * 60_000)
            for src in SOURCES:
                prefix = f"vp_session_{src}"
                row.update(profile_features(session["hist"][src], close_prices[idx], prefix,
                                            session["minutes"], elapsed, session_full))
            if previous_day is not None:
                prev_date = (pd.Timestamp(day, tz="UTC") - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
                prev_full = previous_day["date"] == prev_date and previous_day["minutes"] == 1440
                for src in SOURCES:
                    prefix = f"vp_previous_day_{src}"
                    row.update(profile_features(previous_day["hist"][src], close_prices[idx], prefix,
                                                previous_day["minutes"], 1440, prev_full))
            else:
                for src in SOURCES:
                    prefix = f"vp_previous_day_{src}"
                    row.update(profile_features({}, close_prices[idx], prefix, 0, 1440, False))
            output_rows.append(row)

        def emit_until(boundary_ms):
            nonlocal close_i, last_finalized
            while close_i < len(closes) and int(closes[close_i]) <= boundary_ms:
                c = int(closes[close_i])
                # Complete only minute buckets strictly before the decision close.
                target_last_minute = c - 60_000
                next_m = (last_finalized + 60_000) if last_finalized is not None else None
                if next_m is not None:
                    while next_m <= target_last_minute:
                        finalize_minute(next_m, {}, {}, {}, 0.0)
                        next_m += 60_000
                emit_one_close(close_i)
                close_i += 1

        for row in reader:
            total_rows += 1
            try:
                if row["instrument_name"] != "BTC-USDT-SWAP":
                    invalid_rows += 1
                    continue
                ts = int(row["created_time"])
                price = float(row["price"])
                size = float(row["size"])
                side = row["side"].lower()
                src = row["source"]
                tid = row["trade_id"]
            except Exception:
                invalid_rows += 1
                continue
            if ts < previous_ts:
                out_of_order += 1
                raise ValueError(f"Trade timestamp out of order at row {total_rows}: {ts} < {previous_ts}")
            if tid == previous_trade_id:
                adjacent_duplicate_ids += 1
            previous_ts, previous_trade_id = ts, tid
            if first_trade_ms is None:
                first_trade_ms = ts
            last_trade_ms = ts
            if ts < START_MS:
                pre_window_rows += 1
            elif ts < END_MS:
                in_window_rows += 1
            else:
                post_window_rows += 1
            source_rows[src] = source_rows.get(src, 0) + 1
            source_qty[src] = source_qty.get(src, 0.0) + size
            if price <= 0 or size <= 0:
                invalid_rows += 1
                continue
            if side not in ("buy", "sell"):
                unknown_sides += 1
                buy_qty = sell_qty = 0.0
            else:
                buy_qty = size if side == "buy" else 0.0
                sell_qty = size if side == "sell" else 0.0
            if src not in ("0", "1"):
                unknown_sources += 1
            all_src = minute_all
            if minute_start is None:
                minute_start = ts // 60_000 * 60_000
            new_minute = ts // 60_000 * 60_000
            if new_minute != minute_start:
                finalize_minute(minute_start, minute_normal, minute_rpi, minute_all, minute_rpi_qty)
                emit_until(new_minute)
                # Fill any completed no-trade minutes after the last decision close.
                next_m = (last_finalized + 60_000) if last_finalized is not None else minute_start + 60_000
                while next_m < new_minute:
                    finalize_minute(next_m, {}, {}, {}, 0.0)
                    next_m += 60_000
                minute_start = new_minute
                minute_normal, minute_rpi, minute_all = {}, {}, {}
                minute_rpi_qty = 0.0

            vals = minute_all.get(price)
            if vals is None:
                vals = [0.0, 0.0, 0.0]
                minute_all[price] = vals
            vals[0] += size; vals[1] += buy_qty; vals[2] += sell_qty
            if src == "0":
                vals = minute_normal.get(price)
                if vals is None:
                    vals = [0.0, 0.0, 0.0]
                    minute_normal[price] = vals
                vals[0] += size; vals[1] += buy_qty; vals[2] += sell_qty
            elif src == "1":
                vals = minute_rpi.get(price)
                if vals is None:
                    vals = [0.0, 0.0, 0.0]
                    minute_rpi[price] = vals
                vals[0] += size; vals[1] += buy_qty; vals[2] += sell_qty
                minute_rpi_qty += size

        if minute_start is not None:
            finalize_minute(minute_start, minute_normal, minute_rpi, minute_all, minute_rpi_qty)
            emit_until(minute_start + 60_000)
        if close_i < len(closes):
            raise ValueError(f"Panel has {len(closes)-close_i} closes beyond trade source coverage")

    profile = pd.DataFrame(output_rows).sort_values("close_ms").reset_index(drop=True)
    if len(profile) != len(panel):
        raise ValueError(f"Profile rows {len(profile)} do not match panel rows {len(panel)}")
    # POC migration is a state change between completed decision rows.
    for name in list(WINDOWS) + ["session", "previous_day"]:
        for src in SOURCES:
            col = f"vp_{name}_{src}_poc_price"
            if col in profile:
                profile[f"vp_{name}_{src}_poc_migration_5m_bps"] = profile[col].pct_change() * 10000

    merged = panel.merge(profile.drop(columns=["close"]), on="close_ms", how="left", validate="one_to_one")
    merged["split"] = np.where(merged.close_ms < SPLIT_MS, "development_oct01_20",
                               "later_period_previously_inspected_oct21_31")
    merged["utc_date"] = pd.to_datetime(merged.close_ms, unit="ms", utc=True).dt.strftime("%Y-%m-%d")
    merged.to_parquet(OUT / "btc_5m_panel_with_volume_profiles.parquet", index=False)
    profile.to_csv(OUT / "volume_profile_features.csv", index=False)

    feature_cols = []
    for col in profile.columns:
        if col in ("close_ms", "close"):
            continue
        if any(token in col for token in (
            "_poc_distance_bps", "_vah_distance_bps", "_val_distance_bps",
            "_value_location", "_value_area_width_bps", "_value_area_share",
            "_poc_share", "_delta_ratio", "_profile_hhi", "_profile_skew",
            "_nearest_hvn_distance_bps", "_nearest_lvn_distance_bps",
            "_poc_migration_5m_bps", "_above_value", "_below_value"
        )):
            if pd.api.types.is_numeric_dtype(profile[col]):
                feature_cols.append(col)

    screen = []
    for feature in feature_cols:
        dev = merged.loc[merged.close_ms < SPLIT_MS, feature].dropna()
        if len(dev) < 100 or dev.nunique() < 2:
            continue
        q25, q75 = float(dev.quantile(.25)), float(dev.quantile(.75))
        for h in HORIZONS:
            for side in ("long", "short"):
                outcome = f"{side}_exec_plus_2bps_stress_{h}m_bps"
                if outcome not in merged:
                    continue
                for split_name, g in merged.groupby("split"):
                    x = pd.to_numeric(g[feature], errors="coerce")
                    y = pd.to_numeric(g[outcome], errors="coerce")
                    ok = x.notna() & y.notna()
                    n = int(ok.sum())
                    if n >= 50 and x[ok].nunique() > 1 and y[ok].nunique() > 1:
                        rho = float(spearmanr(x[ok], y[ok]).statistic)
                    else:
                        rho = np.nan
                    low, high = x[ok] <= q25, x[ok] >= q75
                    low_mean = float(y[ok][low].mean()) if low.sum() else np.nan
                    high_mean = float(y[ok][high].mean()) if high.sum() else np.nan
                    screen.append({
                        "feature": feature, "horizon_min": h, "side": side, "split": split_name,
                        "rows": n, "active_dates": int(g.loc[ok, "utc_date"].nunique()),
                        "spearman_rho": rho, "development_q25": q25, "development_q75": q75,
                        "q1_mean_bps": low_mean, "q4_mean_bps": high_mean,
                        "q4_minus_q1_bps": high_mean-low_mean if np.isfinite(high_mean) and np.isfinite(low_mean) else np.nan,
                    })
    pd.DataFrame(screen).to_csv(OUT / "volume_profile_feature_screen.csv", index=False)

    # Predeclared level-cross/reclaim event studies for the primary normal-trade profiles.
    event_rows = []
    for name in ("1h", "4h", "24h", "session"):
        vah = f"vp_{name}_normal_vah_price"
        val = f"vp_{name}_normal_val_price"
        if vah not in merged or val not in merged:
            continue
        prev_close = merged.close.shift(1)
        prev_vah, prev_val = merged[vah].shift(1), merged[val].shift(1)
        # Freeze the level from the prior completed decision row. Comparing
        # the current close with the current rolling VAH/VAL would let the
        # reference level move during the event and could create false crosses
        # or reclaims unrelated to price trading through the level.
        event_defs = {
            "cross_above_prior_vah": (merged.close > prev_vah) & (prev_close <= prev_vah),
            "cross_below_prior_val": (merged.close < prev_val) & (prev_close >= prev_val),
            "reclaim_below_prior_vah": (prev_close > prev_vah) & (merged.close <= prev_vah),
            "reclaim_above_prior_val": (prev_close < prev_val) & (merged.close >= prev_val),
        }
        for event_name, mask in event_defs.items():
            for h in HORIZONS:
                for side in ("long", "short"):
                    outcome = f"{side}_exec_plus_2bps_stress_{h}m_bps"
                    for split_name, g in merged.groupby("split"):
                        m = mask.loc[g.index] & g[outcome].notna()
                        y = g.loc[m, outcome]
                        event_rows.append({
                            "profile_window": name, "event": event_name, "horizon_min": h,
                            "side": side, "split": split_name, "events": int(m.sum()),
                            "active_dates": int(g.loc[m, "utc_date"].nunique()) if m.any() else 0,
                            "mean_bps": float(y.mean()) if len(y) else np.nan,
                            "median_bps": float(y.median()) if len(y) else np.nan,
                            "win_rate_pct": float((y > 0).mean()*100) if len(y) else np.nan,
                        })
    pd.DataFrame(event_rows).to_csv(OUT / "volume_profile_level_event_study.csv", index=False)

    metadata = {
        "experiment": "EXP-0023 trade-print volume profile and level acceptance study",
        "source_archive": TRADE_ZIP, "archive_member": member,
        "archive_uncompressed_bytes": member_uncompressed_bytes,
        "schema": expected_cols,
        "time_field": "created_time Unix milliseconds",
        "price_binning": "Exact observed trade-price levels; no unverified tick-size assumption.",
        "primary_source": "source 0 normal trades",
        "sensitivity_sources": "source 1 RPI separately; all sources combined separately",
        "profile_windows": WINDOWS,
        "session_profiles": "UTC day-to-date and previous completed UTC day",
        "value_area": "70% contiguous expansion from POC; adjacent side with larger quantity added first; equal adjacent quantities add both when needed.",
        "causality": "Only trades with exchange timestamp strictly before each completed 5m close are included; windows [t-W,t).",
        "archive_rows": total_rows, "october_in_window_rows": in_window_rows,
        "pre_window_rows": pre_window_rows, "post_window_rows": post_window_rows,
        "source_rows": source_rows, "source_quantity_native": source_qty,
        "first_trade_ms": first_trade_ms, "last_trade_ms": last_trade_ms,
        "out_of_order_timestamps": out_of_order,
        "adjacent_duplicate_trade_ids": adjacent_duplicate_ids,
        "invalid_rows": invalid_rows, "unknown_sides": unknown_sides,
        "unknown_sources": unknown_sources, "profile_rows": len(profile),
        "feature_count": len(feature_cols), "screen_rows": len(screen),
        "event_study_rows": len(event_rows),
        "coverage_note": "The source ends at 2026-10-31 16:00 UTC; final eight hours of October are absent. 24h profiles require 24h source coverage. Previous-day profiles require a complete 1440-minute session.",
        "unit_warning": "Trade size remains native exchange quantity units; do not label BTC/USD until historical contract conversion is verified.",
        "limitations": ["One venue and one month; later October segment previously inspected, not pristine holdout.",
                        "Exact observed price levels are used; no exchange tick size is assumed.",
                        "HVN/LVN use a three-level smoothed local-extrema heuristic and are exploratory descriptors.",
                        "Fixed-horizon rows overlap; correlations and event means are discovery statistics, not executable portfolio returns.",
                        "No claim that volume nodes identify institutions, stops or liquidations."]
    }
    (OUT / "metadata.json").write_text(json.dumps(metadata, indent=2))
    print(json.dumps({k: metadata[k] for k in (
        "archive_rows", "october_in_window_rows", "pre_window_rows", "source_rows",
        "first_trade_ms", "last_trade_ms", "profile_rows", "feature_count",
        "screen_rows", "event_study_rows", "out_of_order_timestamps", "invalid_rows"
    )}, indent=2), flush=True)


if __name__ == "__main__":
    main()
