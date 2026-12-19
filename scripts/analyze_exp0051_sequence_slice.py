from pathlib import Path
import numpy as np
import pandas as pd

BASE = Path("research-input")
OUT = Path("research-output/exp0051-sequence-slice")
OUT.mkdir(parents=True, exist_ok=True)
BOOTSTRAPS = 8000
SEED = 51051
FAMILIES = {"12bar_range_breakdown", "12bar_range_breakout"}


def bh_adjust(p):
    p = np.asarray(p, dtype=float)
    order = np.argsort(p)
    q = np.empty(len(p), dtype=float)
    running = 1.0
    for k in range(len(p) - 1, -1, -1):
        j = order[k]
        running = min(running, p[j] * len(p) / (k + 1))
        q[j] = running
    return q


def cluster_bootstrap(g, column, rng):
    by_day = {
        day: group[column].to_numpy(dtype=float)
        for day, group in g.groupby("date")
    }
    days = sorted(by_day)
    if not days:
        return np.nan, np.nan, np.nan, np.nan, 0
    draws = np.empty(BOOTSTRAPS, dtype=float)
    for i in range(BOOTSTRAPS):
        sampled = rng.choice(days, size=len(days), replace=True)
        draws[i] = np.concatenate([by_day[d] for d in sampled]).mean()
    p = min(1.0, 2 * min(float(np.mean(draws <= 0)), float(np.mean(draws >= 0))))
    lo, hi = np.quantile(draws, [0.025, 0.975])
    return float(g[column].mean()), float(lo), float(hi), float(p), len(days)


def main():
    events = pd.read_csv(BASE / "exp0049_event_ledger.csv")
    paired = pd.read_csv(BASE / "exp0050_paired_event_control_differences.csv")
    outcomes = pd.read_csv(BASE / "exp0050_deoverlapped_event_ledger.csv")

    x = paired.merge(
        events[["id", "ref_dist_post30_bps", "post30_flow_dir", "opposing_depth_change30"]],
        left_on="event_id", right_on="id", validate="one_to_one"
    ).merge(
        outcomes[["event_id", "terminal_net_bps", "first"]],
        on="event_id", validate="one_to_one"
    )
    x = x[x.family.isin(FAMILIES)].copy()
    # Directional distance > 0 means price remained beyond the event reference
    # at the 30-second observation. Positive post-flow means same-direction
    # source-0 aggressive flow persisted. These are proxies, not intent labels.
    x["reference_accepted_30s"] = x.ref_dist_post30_bps > 0
    x["directional_flow_persisted_30s"] = x.post30_flow_dir > 0
    x["opposing_depth_thinned_30s"] = x.opposing_depth_change30 < 0

    rng = np.random.default_rng(SEED)
    rows = []
    for (family, accepted, persisted), g in x.groupby(
        ["family", "reference_accepted_30s", "directional_flow_persisted_30s"],
        dropna=False
    ):
        paired_mean, lo, hi, p, n_days = cluster_bootstrap(g, "diff_bps", rng)
        event_mean, event_lo, event_hi, _, _ = cluster_bootstrap(
            g, "terminal_net_bps", rng
        )
        rows.append({
            "family": family,
            "reference_accepted_30s": bool(accepted),
            "directional_flow_persisted_30s": bool(persisted),
            "n_paired_events": len(g),
            "n_utc_days": n_days,
            "event_mean_net60_bps": event_mean,
            "event_net60_ci_low": event_lo,
            "event_net60_ci_high": event_hi,
            "event_minus_control_mean_bps": paired_mean,
            "paired_ci_low": lo,
            "paired_ci_high": hi,
            "paired_bootstrap_p": p,
            "target_first_rate": float((g.event_first == "target_first").mean()),
            "stop_first_rate": float((g.event_first == "stop_first").mean()),
            "neither_rate": float((g.event_first == "neither_60m").mean()),
            "opposing_depth_thinned_rate": float(g.opposing_depth_thinned_30s.mean()),
        })

    result = pd.DataFrame(rows)
    result["bh_q_8_cells"] = bh_adjust(result.paired_bootstrap_p)
    result.to_csv(OUT / "sequence_state_results.csv", index=False)
    x.to_csv(OUT / "paired_sequence_ledger.csv", index=False)
    print(result.to_string(index=False))


if __name__ == "__main__":
    main()
