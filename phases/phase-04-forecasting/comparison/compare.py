"""P4-06: compare the two Monte Carlo forecasts (P4-04 throughput, P4-05 person-hours).

Reads the saved outputs of both models (they are not re-simulated), aligns the
cumulative distributions week by week and measures how strongly the two weekly
history series are related. Standard library only.

    python3 compare.py           # rewrite comparison.csv and cdf.csv
    python3 compare.py --check   # verify they are current
"""
import argparse
import csv
import io
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
SCEN = {"complete_weeks": "complete_weeks", "include_partial_week": "include_partial_week"}


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def text(header, rows):
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return out.getvalue()


def cdf_throughput():
    """P4-04 saved only the main scenario distribution."""
    return {int(r["weeks"]): float(r["cumulative_probability"])
            for r in read(BASE / "monte-carlo-throughput/distribution.csv")}


def cdf_hours(scenario):
    return {int(r["weeks"]): float(r["cumulative_probability"])
            for r in read(BASE / "monte-carlo-hours/distribution.csv") if r["scenario"] == scenario}


def at(cdf, w):
    keys = [k for k in cdf if k <= w]
    return cdf[max(keys)] if keys else 0.0


def pearson(x, y):
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    return sxy / math.sqrt(sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))


def build():
    tp = {r["scenario"]: r for r in read(BASE / "monte-carlo-throughput/summary.csv")}
    hp = {r["scenario"]: r for r in read(BASE / "monte-carlo-hours/summary.csv")}
    hist = read(BASE / "history/weekly-history.csv")
    est = read(BASE / "three-point-estimates/estimates.csv")

    rows = []
    for sc in SCEN:
        t, h = tp[sc], hp[sc]
        rows.append([sc, "throughput", t["mean_weeks"], t["median_weeks"], t["p80_weeks"], t["p90_weeks"]])
        rows.append([sc, "person_hours", h["mean_weeks"], h["median_weeks"], h["p80_weeks"], h["p90_weeks"]])

    ct, ch = cdf_throughput(), cdf_hours("complete_weeks")
    horizon = max(max(ct), max(ch))
    cdf_rows, max_gap, gap_week = [], 0.0, 0
    for w in range(1, horizon + 1):
        a, b = at(ct, w), at(ch, w)
        cdf_rows.append([w, f"{a:.5f}", f"{b:.5f}", f"{a - b:+.5f}"])
        if abs(a - b) > max_gap:
            max_gap, gap_week = abs(a - b), w

    main = hist[:int(hp["complete_weeks"]["history_weeks"])]
    tasks = [int(r["completed_tasks"]) for r in main]
    hours = [float(r["recorded_person_hours"]) for r in main]
    imputed = sum(int(r["plan_imputed_issues"]) for r in main)
    known = sum(int(r["known_effort_issues"]) for r in main)
    mean_task_h = sum(float(r["most_likely_h"]) for r in est) / len(est)
    req = (sum(float(r["optimistic_h"]) + float(r["most_likely_h"]) + float(r["pessimistic_h"]) for r in est) / 3)
    facts = [
        ["history_weeks", len(main)],
        ["pearson_tasks_vs_hours", f"{pearson(tasks, hours):.3f}"],
        ["zero_weeks_both_series", sum(1 for a, b in zip(tasks, hours) if a == 0 and b == 0)],
        ["plan_imputed_share_main", f"{imputed / known:.3f}"],
        ["mean_tasks_per_week", f"{sum(tasks) / len(tasks):.5f}"],
        ["mean_hours_per_week", f"{sum(hours) / len(hours):.5f}"],
        ["history_hours_per_closed_task", f"{sum(hours) / sum(tasks):.5f}"],
        ["phase5_mean_hours_per_task", f"{req / len(est):.5f}"],
        ["phase5_mode_hours_per_task", f"{mean_task_h:.5f}"],
        ["max_cdf_gap", f"{max_gap:.5f}"],
        ["max_cdf_gap_week", gap_week],
    ]
    return {
        "comparison.csv": text(["scenario", "model", "mean_weeks", "median_weeks", "p80_weeks", "p90_weeks"], rows),
        "cdf.csv": text(["weeks", "throughput_cdf", "person_hours_cdf", "difference"], cdf_rows),
        "facts.csv": text(["metric", "value"], facts),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    files = build()
    if a.check:
        stale = [n for n, t in files.items() if not (HERE / n).exists()
                 or (HERE / n).read_text(encoding="utf-8").replace("\r\n", "\n") != t]
        if stale:
            sys.exit("Устарели: " + ", ".join(stale))
        print("OK")
        return
    for n, t in files.items():
        (HERE / n).write_text(t, encoding="utf-8", newline="\n")
        print(f"--- {n}\n{t}")


if __name__ == "__main__":
    main()
