#!/usr/bin/env python3
"""Build pre-signal, same-date/session 1:1 controls for EXP-0045C.

No forward outcomes are read. Matching uses only the last completed 5m bar
strictly before the candidate signal bar starts. Primary 30m and secondary
180m horizons are handled separately because their overlap-purge requirements
differ. The script emits candidate-pool and balance audits as well as sample
manifests for the event-window extractor.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path
import numpy as np
import pandas as pd

FAMILIES = {"12bar_high_rejection", "12bar_low_rejection"}
FEATURES = [
    "vol30_bps", "prior12_range_bps", "prior5_flow_imbalance", "spread_bps",
    "log_bid_depth_1", "log_ask_depth_1",
    "log_bid_depth_5bps", "log_ask_depth_5bps",
]
CALIPER_SD = 0.75
HORIZONS = {"primary_30m": 30 * 60, "barrier_180m": 180 * 60}


def add_prebar_features(panel: pd.DataFrame) -> pd.DataFrame:
    required = {
        "close_ms", "close", "high", "low", "signed_flow", "total_flow",
        "spread_bps", "bid_depth_1", "ask_depth_1",
        "bid_depth_5bps", "ask_depth_5bps",
    }
    missing = sorted(required - set(panel.columns))
    if missing:
        raise ValueError(f"Panel missing required pre-signal columns: {missing}")
    x = panel.sort_values("close_ms").drop_duplicates("close_ms").reset_index(drop=True).copy()
    x["bar_close_sec"] = (pd.to_numeric(x.close_ms) // 1000).astype("int64")
    ret = np.log(pd.to_numeric(x.close).astype(float) / pd.to_numeric(x.close).astype(float).shift(1)) * 10000
    gap = x.bar_close_sec.diff().eq(300)
    x["ret_1_bps_calc"] = ret.where(gap)
    vol = []
    rng = []
    for i in range(len(x)):
        lo6 = max(0, i - 5)
        lo12 = max(0, i - 11)
        g6 = x.iloc[lo6:i+1]
        g12 = x.iloc[lo12:i+1]
        ok6 = len(g6) == 6 and g6.bar_close_sec.diff().dropna().eq(300).all()
        ok12 = len(g12) == 12 and g12.bar_close_sec.diff().dropna().eq(300).all()
        r = pd.to_numeric(g6.ret_1_bps_calc, errors="coerce").to_numpy(float) if ok6 else np.array([])
        vol.append(float(np.sqrt(np.nansum(r*r))) if ok6 and len(r)==6 and np.isfinite(r).all() else np.nan)
        if ok12:
            c = float(x.close.iloc[i])
            rng.append((float(g12.high.max()) - float(g12.low.min())) / c * 10000 if c else np.nan)
        else:
            rng.append(np.nan)
    x["vol30_bps"] = vol
    x["prior12_range_bps"] = rng
    total = pd.to_numeric(x.total_flow, errors="coerce").replace(0, np.nan)
    x["prior5_flow_imbalance"] = pd.to_numeric(x.signed_flow, errors="coerce") / total
    x["spread_bps"] = pd.to_numeric(x.spread_bps, errors="coerce")
    for src, dst in [
        ("bid_depth_1", "log_bid_depth_1"), ("ask_depth_1", "log_ask_depth_1"),
        ("bid_depth_5bps", "log_bid_depth_5bps"), ("ask_depth_5bps", "log_ask_depth_5bps"),
    ]:
        x[dst] = np.log1p(pd.to_numeric(x[src], errors="coerce").clip(lower=0))
    x["utc_date"] = pd.to_datetime(x.bar_close_sec, unit="s", utc=True).dt.strftime("%Y-%m-%d")
    x["utc_hour"] = pd.to_datetime(x.bar_close_sec, unit="s", utc=True).dt.hour
    return x


def nonoverlap_events(events: pd.DataFrame, horizon_s: int) -> pd.DataFrame:
    """Maximum-cardinality greedy interval schedule for equal-length windows."""
    x = events.sort_values(["entry_sec", "family", "sample_id"]).copy()
    keep, last_end = [], -1
    for idx, row in x.iterrows():
        start = int(row.entry_sec)
        if start >= last_end:
            keep.append(idx)
            last_end = start + horizon_s
    return x.loc[keep].reset_index(drop=True)


def match_one_to_one(events: pd.DataFrame, controls: pd.DataFrame, scales: dict[str, float],
                     horizon_s: int) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    pairs = []
    controls_by_key = {}
    for key, g in controls.groupby(["utc_date", "utc_session"], sort=False):
        controls_by_key[key] = g
    for _, ev in events.iterrows():
        key = (ev.utc_date, int(ev.utc_session))
        pool = controls_by_key.get(key)
        if pool is None or pool.empty:
            continue
        evv = ev[FEATURES].to_numpy(float)
        cv = pool[FEATURES].to_numpy(float)
        diff = (cv - evv) / np.array([scales[c] for c in FEATURES])
        valid = np.isfinite(diff).all(axis=1)
        valid &= (np.abs(diff) <= CALIPER_SD).all(axis=1)
        valid &= (np.abs(pool.utc_hour.to_numpy(dtype=int) - int(ev.utc_hour)) <= 2)
        for j in np.flatnonzero(valid):
            pairs.append((float(np.sqrt(np.square(diff[j]).sum())), str(ev.sample_id),
                          str(pool.iloc[j].sample_id), int(ev.entry_sec), int(pool.iloc[j].entry_sec),
                          pool.iloc[j], ev))
    pairs.sort(key=lambda z: (z[0], z[1], z[2]))
    matched_events, matched_controls = set(), set()
    selected_control_times = []
    rows = []
    for dist, eid, cid, ets, cts, cr, er in pairs:
        if eid in matched_events or cid in matched_controls:
            continue
        if any(abs(cts - t) < horizon_s for t in selected_control_times):
            continue
        matched_events.add(eid); matched_controls.add(cid); selected_control_times.append(cts)
        rows.append({
            "match_id": f"{horizon_s}-{len(rows)+1:04d}",
            "matched_event_id": eid, "matched_control_id": cid,
            "event_entry_sec": ets, "control_entry_sec": cts,
            "event_family": er.family, "event_direction": er.direction,
            "utc_date": er.utc_date, "utc_hour": int(er.utc_hour),
            "distance_z_euclidean": dist,
            **{f"event_{c}": float(er[c]) for c in FEATURES},
            **{f"control_{c}": float(cr[c]) for c in FEATURES},
        })
    m = pd.DataFrame(rows)
    if m.empty:
        return m, pd.DataFrame(), pd.DataFrame()
    sample_rows = []
    for _, z in m.iterrows():
        sample_rows.append({"sample_id": z.matched_event_id, "entry_sec": int(z.event_entry_sec),
                            "role": "event", "family": z.event_family, "direction": z.event_direction,
                            "match_id": z.match_id})
        sample_rows.append({"sample_id": z.matched_control_id, "entry_sec": int(z.control_entry_sec),
                            "role": "control", "family": f"control_for_{z.event_family}",
                            "direction": z.event_direction, "match_id": z.match_id,
                            "matched_event_id": z.matched_event_id})
    samples = pd.DataFrame(sample_rows).sort_values(["entry_sec", "role"]).reset_index(drop=True)
    balance = []
    for c in FEATURES:
        a = m[f"event_{c}"].astype(float); b = m[f"control_{c}"].astype(float)
        sd = float(np.std(np.r_[a.to_numpy(), b.to_numpy()], ddof=1)) or 1.0
        balance.append({"feature": c, "event_mean": float(a.mean()), "control_mean": float(b.mean()),
                        "event_median": float(a.median()), "control_median": float(b.median()),
                        "smd": float((a.mean()-b.mean())/sd), "max_abs_pair_diff_sd":
                        float(np.max(np.abs((a-b)/scales[c])))})
    return m, samples, pd.DataFrame(balance)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--panel", required=True)
    ap.add_argument("--catalogue", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    out = Path(args.output); out.mkdir(parents=True, exist_ok=True)

    panel = add_prebar_features(pd.read_parquet(args.panel))
    cat = pd.read_csv(args.catalogue)
    required_cat = {"signal_bar_start", "entry_sec", "family", "direction"}
    if not required_cat.issubset(cat.columns):
        raise ValueError(f"Catalogue missing {sorted(required_cat-set(cat.columns))}")
    cat["entry_sec"] = pd.to_numeric(cat.entry_sec).astype("int64")
    cat["signal_bar_start"] = pd.to_numeric(cat.signal_bar_start).astype("int64")
    close_set = set(panel.bar_close_sec.astype(int))
    panel_by_close = panel.set_index("bar_close_sec", drop=False)
    all_catalogue_times = set(cat.entry_sec.astype(int))
    reject = cat[cat.family.isin(FAMILIES)].copy()
    reject["sample_id"] = [f"event-{int(t)}-{f}" for t, f in zip(reject.entry_sec, reject.family)]
    # Event covariates are read from the last completed 5m bar, which closes
    # exactly when the candidate signal bar begins.
    ev_rows = []
    for _, e in reject.iterrows():
        pre_sec = int(e.signal_bar_start)
        if pre_sec not in panel_by_close.index or int(e.entry_sec) not in close_set:
            continue
        p = panel_by_close.loc[pre_sec]
        row = {c: p[c] for c in FEATURES}
        row.update({"sample_id": e.sample_id, "entry_sec": int(e.entry_sec),
                    "signal_bar_start": pre_sec, "family": e.family, "direction": e.direction,
                    "utc_date": pd.to_datetime(int(e.entry_sec), unit="s", utc=True).strftime("%Y-%m-%d"),
                    "utc_hour": int(pd.to_datetime(int(e.entry_sec), unit="s", utc=True).hour),
                    "utc_session": int(pd.to_datetime(int(e.entry_sec), unit="s", utc=True).hour // 6)})
        ev_rows.append(row)
    events_all = pd.DataFrame(ev_rows)
    if events_all.empty:
        raise RuntimeError("No rejection events could be joined to their pre-signal panel rows")
    # Every catalogue event timestamp is excluded from the non-event control pool.
    candidate_rows = []
    for _, p in panel.iterrows():
        start = int(p.bar_close_sec)
        entry = start + 300
        if entry not in close_set or entry in all_catalogue_times:
            continue
        vals = {c: p[c] for c in FEATURES}
        if not np.isfinite(np.array(list(vals.values()), dtype=float)).all():
            continue
        candidate_rows.append({**vals, "sample_id": f"control-{entry}", "entry_sec": entry,
                               "signal_bar_start": start,
                               "utc_date": pd.to_datetime(entry, unit="s", utc=True).strftime("%Y-%m-%d"),
                               "utc_hour": int(pd.to_datetime(entry, unit="s", utc=True).hour),
                               "utc_session": int(pd.to_datetime(entry, unit="s", utc=True).hour // 6)})
    controls_all = pd.DataFrame(candidate_rows)
    if controls_all.empty:
        raise RuntimeError("No eligible complete non-event 5m control bars")

    scales = {}
    for c in FEATURES:
        sd = float(pd.to_numeric(panel[c], errors="coerce").std())
        scales[c] = sd if np.isfinite(sd) and sd > 1e-12 else 1.0

    summaries, candidate_audit = [], []
    for label, horizon_s in HORIZONS.items():
        # Purge positive-event forward windows from the entire rejection catalogue.
        # This is conservative: controls cannot overlap any rejection event's
        # forward outcome interval, including events omitted by interval purging.
        reject_times = np.sort(reject.entry_sec.to_numpy(dtype=np.int64))
        def overlaps_event(t):
            j = np.searchsorted(reject_times, t)
            for k in (j-1, j):
                if 0 <= k < len(reject_times) and abs(int(t)-int(reject_times[k])) < horizon_s:
                    return True
            return False
        controls = controls_all[~controls_all.entry_sec.map(overlaps_event)].copy()
        events = nonoverlap_events(events_all, horizon_s)
        # Candidate availability per event before feature calipers and without replacement.
        for _, ev in events.iterrows():
            pool = controls[(controls.utc_date==ev.utc_date)&(controls.utc_session==ev.utc_session)&((controls.utc_hour-ev.utc_hour).abs()<=2)]
            candidate_audit.append({"horizon":label,"event_id":ev.sample_id,"family":ev.family,
                                    "event_entry_sec":int(ev.entry_sec),"same_date_hour_control_pool":len(pool)})
        m, samples, balance = match_one_to_one(events, controls, scales, horizon_s)
        if not m.empty:
            m.to_csv(out/f"matches_{label}.csv", index=False)
            samples.to_csv(out/f"matched_samples_{label}.csv", index=False)
            balance.to_csv(out/f"balance_{label}.csv", index=False)
        else:
            pd.DataFrame().to_csv(out/f"matches_{label}.csv", index=False)
            pd.DataFrame().to_csv(out/f"matched_samples_{label}.csv", index=False)
            pd.DataFrame().to_csv(out/f"balance_{label}.csv", index=False)
        summaries.append({
            "horizon":label,"purge_seconds":horizon_s,
            "rejection_events_catalogue":len(reject),"events_with_prebar_features":len(events_all),
            "events_after_nonoverlap_purge":len(events),
            "candidate_controls_before_event_purge":len(controls_all),
            "candidate_controls_after_event_purge":len(controls),
            "matched_pairs":len(m),"unmatched_events":len(events)-len(m),
            "caliper_sd":CALIPER_SD,"one_to_one_without_replacement":True,
            "same_utc_date_and_6h_utc_session":True,"maximum_utc_hour_difference":2,
            "matching_features":FEATURES,
            "outcomes_read":False,
        })
    pd.DataFrame(candidate_audit).to_csv(out/"control_pool_by_event.csv",index=False)
    (out/"metadata.json").write_text(json.dumps({
        "experiment":"EXP-0045C pre-signal matched-control pool audit",
        "discovery_window":"October 2026 only",
        "panel_rows":len(panel),"catalogue_rows":len(cat),
        "rejection_catalogue_events":len(reject),
        "features":FEATURES,"caliper_sd":CALIPER_SD,
        "matching_rule":"1:1 greedy global minimum standardized Euclidean distance, no control reuse, selected control outcome windows mutually non-overlapping",
        "time_rule":"same UTC date and 6-hour UTC session, with maximum absolute UTC-hour difference of 2 hours",
        "pre_signal_rule":"covariates from last completed 5m panel row closing exactly at signal_bar_start; the signal bar itself and all forward outcomes are excluded",
        "control_exclusions":"all EXP-0043 catalogue timestamps and any candidate control whose forward outcome interval overlaps a rejection event's forward interval",
        "horizons":summaries,
        "caveats":["This is a control-pool/matching feasibility audit, not an outcome analysis.",
                   "Panel spread/depth are last-completed-5m values, not second-level L2; second-level pre-signal L2 windows still need extraction.",
                   "One-to-one greedy matching is not optimal matching; balance and attrition are reported.",
                   "Hourly OI/positioning is not included in matching because its October coverage is partial and it is not needed for the base liquidity question.",
                   "October 21-31 is not a pristine holdout; November remains frozen."]
    }, indent=2))
    print((out/"metadata.json").read_text(), flush=True)


if __name__ == "__main__":
    main()
