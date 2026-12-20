#!/usr/bin/env python3
"""EXP-0056 feasibility audit: October 2026 OKX 50-level book wall observability.

This stage checks source coverage and descriptive support only. It does not
inspect forward price outcomes, select a trading rule, or infer cancellations.
"""
from __future__ import annotations
import csv, gzip, json, os, shutil, tempfile
from pathlib import Path
import duckdb
from huggingface_hub import hf_hub_download

REPO = "ndeda/btc-okx-market-data"
ROOT = Path("research-output/exp0056-wall-feasibility")
DAYS = range(1, 32)
LEVELS = 50

def main():
    token = os.getenv("HF_TOKEN")
    if not token:
        raise RuntimeError("Missing HF_TOKEN")
    ROOT.mkdir(parents=True, exist_ok=True)
    db = duckdb.connect()
    db.execute("SET memory_limit='5GB'")
    db.execute("SET threads=2")
    coverage, distributions = [], []

    for day in DAYS:
        date = f"2026-10-{day:02d}"
        rel = f"raw/okx/orderbook_50/2026/10/BTC-USDT-SWAP.OK-{date}.csv.gz"
        cache = Path(tempfile.mkdtemp(prefix="exp0056-hf-"))
        try:
            path = hf_hub_download(repo_id=REPO, repo_type="dataset", filename=rel,
                                   cache_dir=str(cache), token=token)
            with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as f:
                header = next(csv.reader(f))
            required = {"exchTimeMs", "bid_1_px", "ask_1_px", "bid_1_qty", "ask_1_qty"}
            for side in ("bid", "ask"):
                for i in range(1, LEVELS + 1):
                    required.update({f"{side}_{i}_px", f"{side}_{i}_qty"})
            missing = sorted(required - set(header))
            if missing:
                raise RuntimeError(f"{date}: missing 50-level columns: {missing[:12]}")
            cols = {c: ("BIGINT" if c in ("timeMs", "exchTimeMs") else
                        "DOUBLE" if c.endswith(("_px", "_qty")) else
                        "BIGINT" if c.endswith("_ordCnt") else "VARCHAR") for c in header}
            col_sql = "{" + ", ".join("'" + k + "': '" + v + "'" for k, v in cols.items()) + "}"
            csv_path = str(path).replace("'", "''")

            expected_start = 1790812800 + (day - 1) * 86400
            expected_end = expected_start + 86399
            mid = "((bid_1_px + ask_1_px) / 2.0)"
            exprs = []
            for side in ("bid", "ask"):
                for band, lo, hi in (("0_1", 0, 1), ("1_2", 1, 2),
                                     ("2_5", 2, 5), ("5_10", 5, 10)):
                    if side == "bid":
                        dist = f"(({mid} - {side}_{{i}}_px) / NULLIF({mid},0) * 10000.0)"
                    else:
                        dist = f"(({side}_{{i}}_px - {mid}) / NULLIF({mid},0) * 10000.0)"
                    qty_terms, depth_terms = [], []
                    for i in range(1, LEVELS + 1):
                        d = dist.format(i=i)
                        qty_terms.append(f"CASE WHEN {d} >= {lo} AND {d} < {hi} AND {side}_{i}_qty > 0 THEN {side}_{i}_qty END")
                        depth_terms.append(f"CASE WHEN {d} >= {lo} AND {d} < {hi} AND {side}_{i}_qty > 0 THEN {side}_{i}_qty ELSE 0 END")
                    exprs.append(f"greatest({','.join(qty_terms)}) AS max_{side}_{band}")
                    exprs.append(f"({' + '.join(depth_terms)}) AS depth_{side}_{band}")
            # Measure the furthest valid price distance across every recorded level.
            bid_distances = [f"(({mid}-bid_{i}_px)/NULLIF({mid},0)*10000.0)" for i in range(1, LEVELS+1)]
            ask_distances = [f"((ask_{i}_px-{mid})/NULLIF({mid},0)*10000.0)" for i in range(1, LEVELS+1)]
            bid_inversions = " + ".join(f"CASE WHEN bid_{i}_px < bid_{i+1}_px THEN 1 ELSE 0 END" for i in range(1, LEVELS))
            ask_inversions = " + ".join(f"CASE WHEN ask_{i}_px > ask_{i+1}_px THEN 1 ELSE 0 END" for i in range(1, LEVELS))
            q = f"""
              WITH raw AS (
                SELECT CAST(FLOOR(exchTimeMs/1000.0) AS BIGINT) sec, exchTimeMs,
                       {mid} AS mid,
                       ((ask_1_px-bid_1_px)/NULLIF({mid},0)*10000.0) AS spread_bps,
                       (({mid}-bid_50_px)/NULLIF({mid},0)*10000.0) AS bid50_dist_bps,
                       ((ask_50_px-{mid})/NULLIF({mid},0)*10000.0) AS ask50_dist_bps,
                       greatest({','.join(bid_distances)}) AS max_bid_level_dist_bps,
                       greatest({','.join(ask_distances)}) AS max_ask_level_dist_bps,
                       ({bid_inversions}) AS bid_level_order_inversions,
                       ({ask_inversions}) AS ask_level_order_inversions,
                       {', '.join(exprs)}
                FROM read_csv('{csv_path}', header=true, auto_detect=false,
                     columns={col_sql}, delim=',', quote='"', escape='"', nullstr='')
              ), sec AS (
                SELECT sec,
                  arg_max(exchTimeMs,exchTimeMs) exchTimeMs,
                  arg_max(mid,exchTimeMs) mid,
                  arg_max(spread_bps,exchTimeMs) spread_bps,
                  arg_max(bid50_dist_bps,exchTimeMs) bid50_dist_bps,
                  arg_max(ask50_dist_bps,exchTimeMs) ask50_dist_bps,
                  arg_max(max_bid_level_dist_bps,exchTimeMs) max_bid_level_dist_bps,
                  arg_max(max_ask_level_dist_bps,exchTimeMs) max_ask_level_dist_bps,
                  arg_max(bid_level_order_inversions,exchTimeMs) bid_level_order_inversions,
                  arg_max(ask_level_order_inversions,exchTimeMs) ask_level_order_inversions,
                  arg_max(depth_bid_0_1+depth_bid_1_2+depth_bid_2_5,exchTimeMs) depth_bid_0_5,
                  arg_max(depth_ask_0_1+depth_ask_1_2+depth_ask_2_5,exchTimeMs) depth_ask_0_5,
                  {', '.join(f'arg_max(max_{s}_{b},exchTimeMs) max_{s}_{b}, arg_max(depth_{s}_{b},exchTimeMs) depth_{s}_{b}' for s in ('bid','ask') for b in ('0_1','1_2','2_5','5_10'))}
                FROM raw WHERE sec BETWEEN {expected_start} AND {expected_end} GROUP BY sec
              ), valid_sec AS (
                SELECT * FROM sec WHERE mid>0 AND spread_bps>=0
              ), gaps AS (
                SELECT sec, sec-lag(sec) OVER (ORDER BY sec) gap_s FROM valid_sec
              )
              SELECT
                (SELECT count(*) FROM raw) archive_raw_rows,
                (SELECT count(*) FROM sec) observed_seconds,
                (SELECT count(*) FROM sec WHERE NOT COALESCE(mid>0 AND spread_bps>=0,FALSE)) invalid_quote_seconds,
                (SELECT count(*) FROM raw WHERE sec BETWEEN {expected_start} AND {expected_end}) in_day_raw_rows,
                (SELECT count(*) FROM raw WHERE sec < {expected_start} OR sec > {expected_end}) out_of_day_raw_rows,
                (SELECT min(exchTimeMs) FROM raw WHERE sec < {expected_start} OR sec > {expected_end}) first_out_of_day_ms,
                (SELECT max(exchTimeMs) FROM raw WHERE sec < {expected_start} OR sec > {expected_end}) last_out_of_day_ms,
                count(*) AS unique_seconds,
                min(sec) first_sec, max(sec) last_sec,
                sum(CASE WHEN mid>0 AND spread_bps>=0 THEN 1 ELSE 0 END) valid_quotes,
                sum(CASE WHEN bid50_dist_bps>=10 AND ask50_dist_bps>=10 THEN 1 ELSE 0 END) both_sides_reach_10bps,
                quantile_cont(spread_bps,0.5) median_spread_bps,
                quantile_cont(bid50_dist_bps,0.5) median_bid50_distance_bps,
                quantile_cont(ask50_dist_bps,0.5) median_ask50_distance_bps,
                quantile_cont(max_bid_level_dist_bps,0.5) median_max_bid_level_distance_bps,
                quantile_cont(max_ask_level_dist_bps,0.5) median_max_ask_level_distance_bps,
                sum(CASE WHEN max_bid_level_dist_bps>=10 THEN 1 ELSE 0 END) any_bid_level_reach_10bps_seconds,
                sum(CASE WHEN max_ask_level_dist_bps>=10 THEN 1 ELSE 0 END) any_ask_level_reach_10bps_seconds,
                quantile_cont(bid_level_order_inversions,0.5) median_bid_level_order_inversions,
                quantile_cont(ask_level_order_inversions,0.5) median_ask_level_order_inversions,
                sum(CASE WHEN bid50_dist_bps>=10 THEN 1 ELSE 0 END) bid50_reach_10bps_seconds,
                sum(CASE WHEN ask50_dist_bps>=10 THEN 1 ELSE 0 END) ask50_reach_10bps_seconds,
                quantile_cont(depth_bid_0_1,0.5) median_bid_depth_0_1,
                quantile_cont(depth_ask_0_1,0.5) median_ask_depth_0_1,
                quantile_cont(depth_bid_0_5,0.5) median_bid_depth_0_5,
                quantile_cont(depth_ask_0_5,0.5) median_ask_depth_0_5,
                quantile_cont(depth_bid_5_10,0.5) median_bid_depth_5_10,
                quantile_cont(depth_ask_5_10,0.5) median_ask_depth_5_10,
                quantile_cont(max_bid_0_1,0.90) q90_max_bid_0_1,
                quantile_cont(max_ask_0_1,0.90) q90_max_ask_0_1,
                quantile_cont(max_bid_0_1,0.95) q95_max_bid_0_1,
                quantile_cont(max_ask_0_1,0.95) q95_max_ask_0_1,
                quantile_cont(max_bid_1_2,0.95) q95_max_bid_1_2,
                quantile_cont(max_ask_1_2,0.95) q95_max_ask_1_2,
                quantile_cont(max_bid_2_5,0.95) q95_max_bid_2_5,
                quantile_cont(max_ask_2_5,0.95) q95_max_ask_2_5,
                quantile_cont(max_bid_5_10,0.95) q95_max_bid_5_10,
                quantile_cont(max_ask_5_10,0.95) q95_max_ask_5_10,
                (SELECT max(gap_s) FROM gaps) max_gap_s,
                (SELECT sum(CASE WHEN gap_s>1 THEN 1 ELSE 0 END) FROM gaps) gaps_gt_1s
              FROM valid_sec
            """
            row = db.execute(q).fetchone()
            names = [x[0] for x in db.description]
            m = dict(zip(names, row))
            archive_raw_rows = int(m["archive_raw_rows"])
            raw_rows = archive_raw_rows
            in_day_raw_rows = int(m["in_day_raw_rows"])
            out_of_day_raw_rows = int(m["out_of_day_raw_rows"])
            seconds = int(m["unique_seconds"])
            observed_seconds = int(m["observed_seconds"])
            invalid_quote_seconds = int(m["invalid_quote_seconds"])
            if seconds == 0 or m["first_sec"] is None:
                raise RuntimeError(f"{date}: no records inside the requested UTC calendar day")
            first_sec, last_sec = int(m["first_sec"]), int(m["last_sec"])
            # Daily archives may contain a small adjacent-day boundary spill.
            # Preserve and report spill rows, but exclude them from this UTC
            # day's metrics so adjacent dates are never mixed.
            if out_of_day_raw_rows:
                first_spill = int(m["first_out_of_day_ms"])
                last_spill = int(m["last_out_of_day_ms"])
                spill_seconds = {first_spill // 1000, last_spill // 1000}
                allowed_boundary_seconds = {expected_start - 1, expected_end + 1}
                if not spill_seconds.issubset(allowed_boundary_seconds) or out_of_day_raw_rows > 100:
                    raise RuntimeError(
                        f"{date}: non-boundary archive spill; rows={out_of_day_raw_rows}, "
                        f"first_ms={first_spill}, last_ms={last_spill}. "
                        "UTC-day filtering is unsafe until archive partition semantics are inspected."
                    )
            if first_sec < expected_start or last_sec > expected_end:
                raise RuntimeError(f"{date}: UTC-day filter failed; bounds {first_sec}..{last_sec}")
            coverage.append({
                "observed_seconds": observed_seconds,
                "invalid_quote_seconds_excluded": invalid_quote_seconds,
                "invalid_quote_pct_of_observed": round(100*invalid_quote_seconds/observed_seconds,5) if observed_seconds else None,
                "median_bid50_distance_bps": float(m["median_bid50_distance_bps"]),
                "median_ask50_distance_bps": float(m["median_ask50_distance_bps"]),
                "median_max_bid_level_distance_bps": float(m["median_max_bid_level_distance_bps"]),
                "median_max_ask_level_distance_bps": float(m["median_max_ask_level_distance_bps"]),
                "any_bid_level_reach_10bps_pct": round(100*int(m["any_bid_level_reach_10bps_seconds"])/seconds,3),
                "any_ask_level_reach_10bps_pct": round(100*int(m["any_ask_level_reach_10bps_seconds"])/seconds,3),
                "median_bid_level_order_inversions": float(m["median_bid_level_order_inversions"]),
                "median_ask_level_order_inversions": float(m["median_ask_level_order_inversions"]),
                "bid50_reach_10bps_pct": round(100*int(m["bid50_reach_10bps_seconds"])/seconds,3),
                "ask50_reach_10bps_pct": round(100*int(m["ask50_reach_10bps_seconds"])/seconds,3),
                "date_utc": date, "raw_rows": archive_raw_rows, "archive_raw_rows": archive_raw_rows,
                "in_day_raw_rows": in_day_raw_rows,
                "out_of_day_boundary_rows": out_of_day_raw_rows,
                "first_out_of_day_ms": int(m["first_out_of_day_ms"]) if m["first_out_of_day_ms"] is not None else None,
                "last_out_of_day_ms": int(m["last_out_of_day_ms"]) if m["last_out_of_day_ms"] is not None else None,
                "unique_seconds": seconds,
                "duplicate_rows_within_second": in_day_raw_rows-seconds,
                "first_sec": int(m["first_sec"]), "last_sec": int(m["last_sec"]),
                "max_gap_seconds": int(m["max_gap_s"] or 0),
                "gaps_gt_1s": int(m["gaps_gt_1s"] or 0),
                "valid_quotes": int(m["valid_quotes"]),
                "both_sides_50th_level_reach_10bps_seconds": int(m["both_sides_reach_10bps"]),
                "pct_seconds_both_sides_reach_10bps": round(100*int(m["both_sides_reach_10bps"])/seconds,3),
                "median_spread_bps": float(m["median_spread_bps"]),
                "median_bid_depth_0_1_native": float(m["median_bid_depth_0_1"]),
                "median_ask_depth_0_1_native": float(m["median_ask_depth_0_1"]),
                "median_bid_depth_0_5_native": float(m["median_bid_depth_0_5"]),
                "median_ask_depth_0_5_native": float(m["median_ask_depth_0_5"]),
                "median_bid_depth_5_10_native": float(m["median_bid_depth_5_10"]),
                "median_ask_depth_5_10_native": float(m["median_ask_depth_5_10"]),
            })
            for side in ("bid","ask"):
                for band in ("0_1","1_2","2_5","5_10"):
                    distributions.append({"date_utc":date,"side":side,"distance_band_bps":band,
                        "q90_max_single_level_native":(float(m[f"q90_max_{side}_{band}"]) if m[f"q90_max_{side}_{band}"] is not None else None) if band=="0_1" else None,
                        "q95_max_single_level_native":float(m[f"q95_max_{side}_{band}"]) if m[f"q95_max_{side}_{band}"] is not None else None})
            print("EXP0056_DAY_DONE", date, "raw_rows", raw_rows, "seconds", seconds,
                  "10bps_coverage_pct", coverage[-1]["pct_seconds_both_sides_reach_10bps"], flush=True)
        finally:
            shutil.rmtree(cache, ignore_errors=True)

    with (ROOT/"daily_coverage.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(coverage[0])); w.writeheader(); w.writerows(coverage)
    with (ROOT/"daily_wall_size_quantiles.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(distributions[0])); w.writeheader(); w.writerows(distributions)
    meta = {
      "experiment":"EXP-0056 wall-interaction feasibility audit",
      "instrument":"OKX BTC-USDT-SWAP","period":"2026-10-01 through 2026-10-31 UTC",
      "days_processed":len(coverage),"daily_files":len(coverage),
      "total_raw_rows":sum(x["raw_rows"] for x in coverage),
      "total_unique_seconds":sum(x["unique_seconds"] for x in coverage),
      "all_days_present":len(coverage)==31,
      "total_invalid_quote_seconds_excluded":sum(x["invalid_quote_seconds_excluded"] for x in coverage),
      "max_daily_invalid_quote_pct":max(x["invalid_quote_pct_of_observed"] for x in coverage),
      "all_analysis_rows_within_utc_date":True,
      "valid_quote_seconds_only_for_depth_metrics":True,
      "total_out_of_day_boundary_rows":sum(x["out_of_day_boundary_rows"] for x in coverage),
      "max_gap_seconds_over_month":max(x["max_gap_seconds"] for x in coverage),
      "total_gaps_gt_1s":sum(x["gaps_gt_1s"] for x in coverage),
      "median_daily_10bps_ladder_coverage_pct":sorted(x["pct_seconds_both_sides_reach_10bps"] for x in coverage)[len(coverage)//2],
      "limitations":[
        "This is a source and descriptive-support audit only; it does not inspect forward outcomes.",
        "The 50-level archive is aggregated displayed depth, not individual orders or owner identity.",
        "A price-level quantity change is not classified as cancellation, execution or intent.",
        "The 50th-level price distance is not assumed to be the maximum ladder distance; all 50 levels are audited separately.",
        "Level-order inversions are reported as a source-layout diagnostic, not silently corrected.",
        "The daily q95 size summaries are descriptive only, not causal rolling thresholds or event definitions.",
        "Native exchange quantity units are retained; no BTC/notional conversion is asserted."
      ]
    }
    (ROOT/"metadata.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps(meta,indent=2),flush=True)
    if len(coverage)!=31 or sum(x["unique_seconds"] for x in coverage)==0:
        raise RuntimeError("Incomplete monthly source coverage")
if __name__=="__main__":
    main()
