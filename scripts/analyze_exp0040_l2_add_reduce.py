#!/usr/bin/env python3
"""EXP-0040: October 2026 gross displayed L2 additions/reductions and price response.

This measures changes in displayed quantity at price levels, NOT individual orders
or verified cancellations. The 5000-level archive is replayed from snapshots and
absolute-quantity updates. October only; no November inputs.
"""
from __future__ import annotations
import argparse, gzip, json, tarfile, heapq
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
import numpy as np
import pandas as pd
from huggingface_hub import hf_hub_download

REPO = "ndeda/btc-okx-market-data"
BANDS = (1, 2, 5, 10, 25, 50)
HORIZONS = (5, 15, 30, 60, 300)
OUT = Path("research-output/exp0040")


def apply_snapshot(levels, heap, items, reverse=False):
    levels.clear(); heap.clear()
    for item in items:
        if len(item) < 2: continue
        p, q = float(item[0]), float(item[1])
        if q > 0:
            levels[p] = q
            heapq.heappush(heap, -p if reverse else p)


def best_price(levels, heap, reverse=False):
    while heap:
        p = -heap[0] if reverse else heap[0]
        if p in levels and levels[p] > 0:
            return p
        heapq.heappop(heap)
    return np.nan


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2026-10-01")
    ap.add_argument("--end", default="2026-10-31")
    ap.add_argument("--output", default=str(OUT))
    args = ap.parse_args()
    out = Path(args.output); out.mkdir(parents=True, exist_ok=True)
    start = date.fromisoformat(args.start); end = date.fromisoformat(args.end)
    if start < date(2026,10,1) or end > date(2026,10,31) or start > end:
        raise ValueError("EXP-0040 is restricted to October 2026")
    all_daily = []
    coverage = []
    day = start
    while day <= end:
        ds = day.isoformat()
        rel = f"raw/okx/orderbook_5000/2026/10/BTC-USDT-SWAP-L2orderbook-5000lv-{ds}.tar.gz"
        local = hf_hub_download(repo_id=REPO, repo_type="dataset", filename=rel, token=None)
        asks, bids = {}, {}
        ask_heap, bid_heap = [], []
        rows = []
        bucket_sec = None
        agg = None
        previous_ts = None
        counts = defaultdict(int)
        total = 0
        first_ts = last_ts = None

        def new_agg(sec):
            a = {"sec": int(sec)}
            for side in ("bid","ask"):
                for kind in ("add","reduce"):
                    for band in BANDS:
                        a[f"{side}_{kind}_{band}bps"] = 0.0
                        a[f"{side}_{kind}_levels_{band}bps"] = 0
            a.update({"mid":np.nan,"spread_bps":np.nan,"updates":0})
            return a

        def flush():
            nonlocal agg
            if agg is not None:
                rows.append(agg)
                agg = None

        def change(side, levels, heap, items, mid_before):
            reverse = side == "bid"
            for item in items:
                if len(item) < 2: continue
                p, qnew = float(item[0]), float(item[1])
                qold = float(levels.get(p, 0.0))
                qnew = max(qnew, 0.0)
                delta_add = max(qnew-qold, 0.0)
                delta_reduce = max(qold-qnew, 0.0)
                if qnew > 0:
                    levels[p] = qnew
                    if qold <= 0:
                        heapq.heappush(heap, -p if reverse else p)
                else:
                    levels.pop(p, None)
                if not np.isfinite(mid_before) or mid_before <= 0: continue
                dist = abs(p/mid_before-1.0)*10000.0
                for band in BANDS:
                    if dist <= band:
                        if delta_add:
                            agg[f"{side}_add_{band}bps"] += delta_add
                            agg[f"{side}_add_levels_{band}bps"] += 1
                        if delta_reduce:
                            agg[f"{side}_reduce_{band}bps"] += delta_reduce
                            agg[f"{side}_reduce_levels_{band}bps"] += 1

        with tarfile.open(local, mode="r|gz") as archive:
            for member in archive:
                if not member.isfile() or not member.name.endswith(".data"): continue
                stream = archive.extractfile(member)
                if stream is None: continue
                for raw in stream:
                    if not raw.strip(): continue
                    obj = json.loads(raw)
                    ts = int(obj["ts"]); action = str(obj.get("action","missing"))
                    total += 1; counts[action] += 1
                    if previous_ts is not None and ts < previous_ts:
                        counts["out_of_order"] += 1
                        raise ValueError(f"Out-of-order timestamp in {ds}: {ts} < {previous_ts}")
                    previous_ts = ts
                    first_ts = ts if first_ts is None else first_ts
                    last_ts = ts
                    sec = ts // 1000
                    if bucket_sec is not None and sec != bucket_sec:
                        flush()
                    if agg is None:
                        agg = new_agg(sec); bucket_sec = sec
                    if action == "snapshot":
                        apply_snapshot(asks, ask_heap, obj.get("asks",[]), False)
                        apply_snapshot(bids, bid_heap, obj.get("bids",[]), True)
                    elif action == "update":
                        mid_before = np.nan
                        ba = best_price(asks, ask_heap, False)
                        bb = best_price(bids, bid_heap, True)
                        if np.isfinite(ba) and np.isfinite(bb) and ba+bb>0:
                            mid_before=(ba+bb)/2.0
                        change("ask", asks, ask_heap, obj.get("asks",[]), mid_before)
                        change("bid", bids, bid_heap, obj.get("bids",[]), mid_before)
                        agg["updates"] += 1
                    else:
                        raise ValueError(f"Unknown L2 action {action!r} on {ds}")
                    ba = best_price(asks, ask_heap, False)
                    bb = best_price(bids, bid_heap, True)
                    if np.isfinite(ba) and np.isfinite(bb) and ba+bb>0:
                        agg["mid"]=(ba+bb)/2.0
                        agg["spread_bps"]=(ba-bb)/agg["mid"]*10000.0
        flush()
        frame = pd.DataFrame(rows)
        if frame.empty:
            raise ValueError(f"No reconstructed second buckets for {ds}")
        frame.to_parquet(out/f"book_changes_{ds}.parquet", index=False)
        coverage.append({"date":ds,"archive":rel,"compressed_bytes":Path(local).stat().st_size,
                         "first_ts_ms":first_ts,"last_ts_ms":last_ts,
                         "seconds_with_updates":len(frame),"records":total,
                         "action_counts":dict(counts),"rows_with_mid":int(frame.mid.notna().sum())})
        all_daily.append(frame)
        print(json.dumps(coverage[-1]), flush=True)
        day += timedelta(days=1)

    d = pd.concat(all_daily, ignore_index=True).sort_values("sec").drop_duplicates("sec", keep="last").reset_index(drop=True)
    if (np.diff(d.sec.to_numpy(dtype=np.int64)) <= 0).any():
        raise ValueError("Second buckets are not strictly increasing after concatenation")
    d["dt"] = pd.to_datetime(d.sec, unit="s", utc=True)
    # Month-wide gross flow accounting: directly compare displayed quantity
    # added and reduced, by side and distance band, for October and each UTC day.
    d["utc_date"] = d.dt.dt.strftime("%Y-%m-%d")
    gross_rows = []
    for band in BANDS:
        for side in ("bid", "ask"):
            add_col = f"{side}_add_{band}bps"
            reduce_col = f"{side}_reduce_{band}bps"
            periods = [("October", d)] + [(day, g) for day, g in d.groupby("utc_date", sort=True)]
            for label, frame in periods:
                added = float(frame[add_col].sum())
                reduced = float(frame[reduce_col].sum())
                gross_rows.append({
                    "period": label, "band_bps": band, "side": side,
                    "gross_displayed_qty_added_native": added,
                    "gross_displayed_qty_reduced_native": reduced,
                    "net_displayed_qty_change_native": added-reduced,
                    "reduction_to_addition_ratio": reduced/added if added > 0 else np.nan,
                    "seconds_with_additions": int((frame[add_col] > 0).sum()),
                    "seconds_with_reductions": int((frame[reduce_col] > 0).sum())
                })
    pd.DataFrame(gross_rows).to_csv(out/"gross_add_reduce_by_day_and_band.csv", index=False)
    # Primary event threshold is a past-only rolling 1h 99th percentile.
    families = [
        ("bid_add_10bps","long","bid_addition"),
        ("bid_reduce_10bps","short","bid_reduction"),
        ("ask_add_10bps","short","ask_addition"),
        ("ask_reduce_10bps","long","ask_reduction"),
    ]
    indexed = d.set_index("dt")
    events=[]
    for metric, direction, label in families:
        threshold = indexed[metric].rolling("1h", closed="left", min_periods=300).quantile(.99).to_numpy()
        flag = (d[metric].to_numpy() > threshold) & (d[metric].to_numpy() > 0)
        ix = np.flatnonzero(flag)
        last = -10**18
        for i in ix:
            sec = int(d.sec.iloc[i])
            if sec-last < 60: continue
            if not np.isfinite(d.mid.iloc[i]): continue
            events.append({"event_type":label,"direction":direction,"trigger_sec":sec,
                           "trigger_utc":d.dt.iloc[i].isoformat(),"trigger_mid":float(d.mid.iloc[i]),
                           "trigger_spread_bps":float(d.spread_bps.iloc[i]),
                           "gross_changed_qty_native":float(d[metric].iloc[i]),
                           "changed_level_count":int(d[metric.replace("_10bps","_levels_10bps")].iloc[i]),
                           "rolling_1h_q99_native":float(threshold[i])})
            last=sec
    ev=pd.DataFrame(events)
    sec_to_i={int(s):i for i,s in enumerate(d.sec.to_numpy(dtype=np.int64))}
    outcomes=[]
    for e in ev.itertuples(index=False):
        i=sec_to_i.get(int(e.trigger_sec))
        if i is None: continue
        entry_i=sec_to_i.get(int(e.trigger_sec)+1)
        if entry_i is None or not np.isfinite(d.mid.iloc[entry_i]): continue
        sign=1 if e.direction=="long" else -1
        for h in HORIZONS:
            exit_i=sec_to_i.get(int(e.trigger_sec)+1+h)
            if exit_i is None or not np.isfinite(d.mid.iloc[exit_i]): continue
            entry=float(d.mid.iloc[entry_i]); exit_mid=float(d.mid.iloc[exit_i])
            if entry<=0 or exit_mid<=0: continue
            gross=sign*np.log(exit_mid/entry)*10000.0
            spread_cost=(float(d.spread_bps.iloc[entry_i])+float(d.spread_bps.iloc[exit_i]))/2.0
            outcomes.append({"event_type":e.event_type,"direction":e.direction,
                             "trigger_sec":int(e.trigger_sec),"trigger_utc":e.trigger_utc,
                             "horizon_sec":h,"gross_mid_response_bps":gross,
                             "spread_crossing_estimate_bps":spread_cost,
                             "net_after_spread_plus2bps":gross-spread_cost-2.0})
    ev.to_csv(out/"events.csv.gz",index=False,compression="gzip")
    od=pd.DataFrame(outcomes)
    od.to_csv(out/"outcomes.csv.gz",index=False,compression="gzip")
    if len(od):
        summary=od.groupby(["event_type","direction","horizon_sec"]).agg(
            events=("trigger_sec","nunique"),active_dates=("trigger_utc",lambda x:pd.to_datetime(x,utc=True).dt.date.nunique()),
            mean_gross_bps=("gross_mid_response_bps","mean"),
            median_gross_bps=("gross_mid_response_bps","median"),
            mean_net_after_spread_plus2bps=("net_after_spread_plus2bps","mean"),
            median_net_after_spread_plus2bps=("net_after_spread_plus2bps","median"),
            win_rate_net_pct=("net_after_spread_plus2bps",lambda x:(x>0).mean()*100),
            p10_net_bps=("net_after_spread_plus2bps",lambda x:x.quantile(.1)),
            p90_net_bps=("net_after_spread_plus2bps",lambda x:x.quantile(.9))).reset_index()
    else:
        summary=pd.DataFrame()
    summary.to_csv(out/"summary.csv",index=False)
    meta={"experiment":"EXP-0040 gross displayed L2 quantity additions/reductions and forward book-mid response",
          "scope":"October 1-31 2026 only; no November data",
          "source":"OKX BTC-USDT-SWAP 5000-level L2 daily TAR.GZ NDJSON .data members",
          "book_replay":"Full snapshots initialise absolute price-level quantities; incremental updates replace absolute quantities at supplied prices; zero quantity removes a displayed price level.",
          "measurement":"For every update, compare old and new displayed quantity at each touched price. Positive delta is displayed quantity added; negative delta is displayed quantity reduced. Attribute changed quantity to pre-update-mid distance bands.",
          "primary_event":"Top-10-bps bid/ask displayed-quantity addition/reduction bursts above past-only rolling 1h q99, 60s event de-duplication.",
          "outcomes":"Next-second book midpoint entry; exact second-bucket midpoint at 5/15/30/60/300s; observed spread-crossing estimate plus 2bps extra round-trip stress.",
          "units":"Native exchange contract quantity; not labelled BTC/USD.",
          "critical_caveats":["A quantity increase is not a count of new individual orders; it may be an order-size increase or replacement.",
            "A quantity reduction is not proof of cancellation; it may be execution, cancellation, amendment, or other book-state change.",
            "Aggregated L2 does not expose order IDs, owners, queue position, hidden reserve, or intent.",
            "Price-level changes are only measured at touched prices and relative to pre-update midpoint; book depth outside archive snapshot coverage is not inferred.",
            "Forward event study is not a matched-control strategy backtest and does not establish a tradable edge.",
            "A missing exact second outcome is omitted, never interpolated or zero-filled.",
            "October 21-31 was previously inspected and is not a pristine holdout."],
          "daily_coverage":coverage,"seconds_with_book_updates":len(d),
          "gross_add_reduce_summary_file":"gross_add_reduce_by_day_and_band.csv",
          "gross_add_reduce_interpretation":"Month/day totals compare displayed quantity increases and decreases at touched price levels. These are not individual order counts; reductions are not proven cancellations and price-level migration can affect interpretation.",
          "event_counts":ev.groupby("event_type").size().to_dict() if len(ev) else {},
          "outcome_rows":len(od)}
    (out/"metadata.json").write_text(json.dumps(meta,indent=2,default=str))
    print(json.dumps({"seconds":len(d),"events":len(ev),"outcomes":len(od),
                      "summary":summary.to_dict(orient="records")},indent=2,default=str),flush=True)

if __name__=="__main__":
    main()
