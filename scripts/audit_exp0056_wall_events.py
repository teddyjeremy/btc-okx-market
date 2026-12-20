#!/usr/bin/env python3
"""EXP-0056 Stage 2 event-catalogue feasibility only.

Uses the maximum single displayed price-level quantity in each side/distance
band, a trailing one-hour q99 threshold excluding the current second, and
new exact-price threshold crossings. No forward outcomes are loaded or tested.
"""
from __future__ import annotations
import csv, gzip, json, os, shutil, tempfile
from pathlib import Path
import duckdb
from huggingface_hub import hf_hub_download

REPO = "ndeda/btc-okx-market-data"
ROOT = Path("research-output/exp0056-wall-events")
LEVELS = 50
BANDS = (("0_1", 0.0, 1.0), ("1_2", 1.0, 2.0), ("2_5", 2.0, 5.0))
LOOKBACK_SECONDS = 3600
MIN_HISTORY_SECONDS = 1800
QUANTILE = 0.99

def sql_metrics(side: str, band: str, lo: float, hi: float, mid: str):
    qtys, pxs, conditions = [], [], []
    for i in range(1, LEVELS + 1):
        if side == "bid":
            dist = f"(({mid}-bid_{i}_px)/NULLIF({mid},0)*10000.0)"
        else:
            dist = f"((ask_{i}_px-{mid})/NULLIF({mid},0)*10000.0)"
        cond = f"({dist}>={lo} AND {dist}<{hi} AND {side}_{i}_qty>0)"
        qtys.append(f"CASE WHEN {cond} THEN {side}_{i}_qty END")
        pxs.append(f"CASE WHEN {cond} THEN {side}_{i}_px END")
    max_qty = f"greatest({','.join(qtys)})"
    band_depth = f"({'+'.join(f'coalesce({q},0)' for q in qtys)})"
    # Preserve the exact price associated with the maximum qualifying quantity.
    px_cases = " ".join(
        f"WHEN {qtys[i-1]} = {max_qty} THEN {side}_{i}_px"
        for i in range(1, LEVELS + 1)
    )
    max_px = f"CASE {px_cases} ELSE NULL END"
    return f"{max_qty} AS max_{side}_{band}_qty, {max_px} AS max_{side}_{band}_px, {band_depth} AS depth_{side}_{band}"

def main():
    token = os.getenv("HF_TOKEN")
    if not token:
        raise RuntimeError("Missing HF_TOKEN")
    ROOT.mkdir(parents=True, exist_ok=True)
    db = duckdb.connect()
    db.execute("SET memory_limit='5GB'")
    db.execute("SET threads=2")
    all_events = []
    daily_rows = []
    for day in range(1, 32):
        date = f"2026-10-{day:02d}"
        rel = f"raw/okx/orderbook_50/2026/10/BTC-USDT-SWAP.OK-{date}.csv.gz"
        cache = Path(tempfile.mkdtemp(prefix="exp0056-events-"))
        try:
            path = hf_hub_download(repo_id=REPO, repo_type="dataset", filename=rel,
                                   cache_dir=str(cache), token=token)
            with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as f:
                header = next(csv.reader(f))
            required = {"exchTimeMs", "bid_1_px", "ask_1_px"}
            for side in ("bid", "ask"):
                for i in range(1, LEVELS + 1):
                    required.update({f"{side}_{i}_px", f"{side}_{i}_qty"})
            missing = sorted(required - set(header))
            if missing:
                raise RuntimeError(f"{date}: missing columns: {missing[:12]}")
            cols = {c: ("BIGINT" if c in ("timeMs", "exchTimeMs") else
                        "DOUBLE" if c.endswith(("_px", "_qty")) else
                        "BIGINT" if c.endswith("_ordCnt") else "VARCHAR") for c in header}
            col_sql = "{" + ", ".join("'" + k + "': '" + v + "'" for k, v in cols.items()) + "}"
            csv_path = str(path).replace("'", "''")
            expected_start = 1790812800 + (day - 1) * 86400
            expected_end = expected_start + 86399
            mid = "((bid_1_px+ask_1_px)/2.0)"
            metric_exprs = []
            for side in ("bid", "ask"):
                for band, lo, hi in BANDS:
                    metric_exprs.append(sql_metrics(side, band, lo, hi, mid))
            select_metrics = ",\n".join(metric_exprs)
            window_exprs = []
            lag_exprs = []
            for side in ("bid", "ask"):
                for band, _, _ in BANDS:
                    key = f"{side}_{band}"
                    window_exprs.append(
                        f"quantile_cont(max_{key}_qty,{QUANTILE}) OVER "
                        f"(ORDER BY sec RANGE BETWEEN {LOOKBACK_SECONDS} PRECEDING AND 1 PRECEDING) AS q99_{key}, "
                        f"count(max_{key}_qty) OVER "
                        f"(ORDER BY sec RANGE BETWEEN {LOOKBACK_SECONDS} PRECEDING AND 1 PRECEDING) AS hist_{key}"
                    )
                    lag_exprs.append(
                        f"lag(max_{key}_qty) OVER (ORDER BY sec) AS prev_qty_{key}, "
                        f"lag(max_{key}_px) OVER (ORDER BY sec) AS prev_px_{key}, "
                        f"lag(q99_{key}) OVER (ORDER BY sec) AS prev_q99_{key}"
                    )
            q = f"""
              WITH raw AS (
                SELECT CAST(FLOOR(exchTimeMs/1000.0) AS BIGINT) sec, exchTimeMs,
                       {mid} AS mid, {select_metrics}
                FROM read_csv('{csv_path}', header=true, auto_detect=false,
                     columns={col_sql}, delim=',', quote='"', escape='"', nullstr='')
                WHERE CAST(FLOOR(exchTimeMs/1000.0) AS BIGINT)
                      BETWEEN {expected_start} AND {expected_end}
                  AND bid_1_px > 0 AND ask_1_px > bid_1_px
              ), latest AS (
                SELECT * FROM raw
                QUALIFY row_number() OVER (PARTITION BY sec ORDER BY exchTimeMs DESC)=1
              ), roll AS (
                SELECT *, {', '.join(window_exprs)}
                FROM latest
              ), lagged AS (
                SELECT *, {', '.join(lag_exprs)}
                FROM roll
              )
              SELECT sec, '{date}' AS date_utc, side_band, max_qty, max_px, band_depth, q99, history_count
              FROM (
                {" UNION ALL ".join(
                    f"SELECT sec, '{date}' AS date_utc, '{side}:{band}' AS side_band, "
                    f"max_{side}_{band}_qty AS max_qty, max_{side}_{band}_px AS max_px, "
                    f"depth_{side}_{band} AS band_depth, "
                    f"q99_{side}_{band} AS q99, hist_{side}_{band} AS history_count, "
                    f"prev_qty_{side}_{band} AS prev_qty, prev_px_{side}_{band} AS prev_px, "
                    f"prev_q99_{side}_{band} AS prev_q99 FROM lagged"
                    for side in ('bid','ask') for band,_,_ in BANDS
                )}
              ) candidates
              WHERE history_count >= {MIN_HISTORY_SECONDS}
                AND max_qty IS NOT NULL AND q99 IS NOT NULL AND max_qty >= q99
                AND band_depth > 0 AND max_qty / band_depth >= 0.10
                AND NOT (prev_px = max_px AND prev_qty >= prev_q99)
              ORDER BY sec, side_band
            """
            rows = db.execute(q).fetchall()
            names = [x[0] for x in db.description]
            day_events = [dict(zip(names, r)) for r in rows]
            for ev in day_events:
                ev["sec"] = int(ev["sec"])
                ev["max_qty"] = float(ev["max_qty"])
                ev["max_px"] = float(ev["max_px"]) if ev["max_px"] is not None else None
                ev["band_depth"] = float(ev["band_depth"])
                ev["size_depth_ratio"] = ev["max_qty"] / ev["band_depth"] if ev["band_depth"] > 0 else None
                ev["q99"] = float(ev["q99"])
                ev["history_count"] = int(ev["history_count"])
                all_events.append(ev)
            by_band = {}
            for side in ("bid","ask"):
                for band,_,_ in BANDS:
                    key=f"{side}:{band}"
                    subset=[x for x in day_events if x["side_band"]==key]
                    by_band[key]=len(subset)
            daily_rows.append({"date_utc":date,"events_total":len(day_events),**{f"events_{k.replace(':','_')}":v for k,v in by_band.items()}})
            print("EXP0056_EVENTS_DAY_DONE",date,"events",len(day_events),flush=True)
        finally:
            shutil.rmtree(cache,ignore_errors=True)

    event_fields=["sec","date_utc","side_band","max_qty","max_px","band_depth","size_depth_ratio","q99","history_count"]
    with (ROOT/"candidate_wall_events.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=event_fields); w.writeheader(); w.writerows(all_events)
    # Deterministic episode grouping: same side-band and exact price, with
    # consecutive candidate appearances no more than 60 seconds apart.
    episodes=[]
    for ev in sorted(all_events, key=lambda x:(x["side_band"], x["max_px"], x["sec"])):
        if episodes and episodes[-1]["side_band"]==ev["side_band"] and episodes[-1]["max_px"]==ev["max_px"] and ev["sec"]-episodes[-1]["episode_end_sec"]<=60:
            episodes[-1]["episode_end_sec"]=ev["sec"]
            episodes[-1]["appearance_count"]+=1
            episodes[-1]["max_size_native"]=max(episodes[-1]["max_size_native"],ev["max_qty"])
            episodes[-1]["max_size_depth_ratio"]=max(episodes[-1]["max_size_depth_ratio"],ev["size_depth_ratio"])
        else:
            episodes.append({
                "side_band":ev["side_band"],"max_px":ev["max_px"],
                "episode_start_sec":ev["sec"],"episode_end_sec":ev["sec"],
                "date_start_utc":ev["date_utc"],"appearance_count":1,
                "max_size_native":ev["max_qty"],"max_size_depth_ratio":ev["size_depth_ratio"],
                "first_q99_native":ev["q99"],"first_band_depth_native":ev["band_depth"]
            })
    with (ROOT/"wall_episodes.csv").open("w",newline="",encoding="utf-8") as f:
        fields=list(episodes[0]) if episodes else ["side_band","max_px","episode_start_sec","episode_end_sec","date_start_utc","appearance_count","max_size_native","max_size_depth_ratio","first_q99_native","first_band_depth_native"]
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(episodes)
    with (ROOT/"daily_event_counts.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(daily_rows[0])); w.writeheader(); w.writerows(daily_rows)
    summary=[]
    for side in ("bid","ask"):
        for band,_,_ in BANDS:
            key=f"{side}:{band}"
            subset=[x for x in all_events if x["side_band"]==key]
            summary.append({"side_band":key,"events":len(subset),
                "active_dates":len({x["date_utc"] for x in subset}),
                "median_size_native":sorted(x["max_qty"] for x in subset)[len(subset)//2] if subset else None,
                "median_threshold_native":sorted(x["q99"] for x in subset)[len(subset)//2] if subset else None})
    with (ROOT/"event_support_summary.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(summary[0])); w.writeheader(); w.writerows(summary)
    meta={
      "experiment":"EXP-0056 Stage 2 event-catalogue feasibility only",
      "period":"2026-10-01 through 2026-10-31 UTC",
      "days_processed":len(daily_rows),"candidate_events":len(all_events),
      "threshold":"past-only trailing 1-hour q99 of per-second maximum single-level quantity in each side/distance band",
      "minimum_history_seconds":MIN_HISTORY_SECONDS,
      "event_rule":"new exact-price threshold crossing with max single-level size >= 10% of total displayed quantity in the same side/distance band (levels 1-50); candidate appearances at same exact price in same side-band within 60 seconds are grouped into one episode",
      "bands":{"primary":["0_1","1_2"],"secondary":["2_5"],"excluded_from_primary":["5_10"]},
      "outcomes_inspected":False,
      "valid_quote_filter":"Only seconds with bid_1_px > 0 and ask_1_px > bid_1_px enter rolling thresholds and event selection; invalid/crossed top quotes are excluded.",
      "stage1_invalid_quote_seconds_excluded_month_total":22,
      "limitations":["Only the largest single level in each side/band is tracked per second for this feasibility pass.",
       "No forward prices or returns are read; this output is event/date support only.",
       "Native exchange quantity units are retained.",
       "Anonymous aggregate levels do not identify owners, intent, cancellations or executions.",
       "October 21-31 is diagnostic only; November remains sealed."]
    }
    (ROOT/"metadata.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps(meta,indent=2),flush=True)
    print("\nEVENT SUPPORT\n",summary,flush=True)

if __name__=="__main__":
    main()
