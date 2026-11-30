"""P4-05: conditional effort-based Monte Carlo forecast (standard library only)."""
import argparse
import csv
import math
import random
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
CUTOFF = date(2026, 11, 18)
SEED = 42
ITERATIONS = 100_000


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_inputs(base):
    packages = [r["code"] for r in read_csv(base / "decomposition/phase5-work-packages.csv")]
    rows = read_csv(base / "three-point-estimates/estimates.csv")
    ids = [r["task"] for r in rows]
    if len(ids) != 10 or len(set(ids)) != 10 or sorted(ids) != sorted(packages):
        raise ValueError("Expected ten unique P4-01 work packages")
    estimates = []
    for r in sorted(rows, key=lambda r: r["task"]):
        o, m, p = (float(r[k]) for k in ("optimistic_h", "most_likely_h", "pessimistic_h"))
        if not (all(map(math.isfinite, (o, m, p))) and 0 < o <= m <= p):
            raise ValueError(f"Invalid triangular parameters: {r['task']}")
        estimates.append((o, m, p))
    history = []
    for r in read_csv(base / "history/weekly-history.csv"):
        week = date.fromisoformat(r["week_start"])
        hours = float(r["recorded_person_hours"])
        tasks, known, missing = (int(r[k]) for k in ("completed_tasks", "known_effort_issues", "missing_effort_issues"))
        if (week.weekday() != 0 or week >= CUTOFF or not math.isfinite(hours)
                or hours < 0 or min(tasks, known, missing) < 0 or known + missing != tasks
                or (known == 0 and hours != 0)):
            raise ValueError(f"Invalid history row: {r}")
        history.append((week, hours, known, missing))
    history.sort()
    if not history or any(b[0] - a[0] != timedelta(days=7) for a, b in zip(history, history[1:])):
        raise ValueError("Expected contiguous calendar weeks")
    return estimates, history


def simulate(estimates, hours, iterations=ITERATIONS, seed=SEED):
    if not hours or any(not math.isfinite(h) or h < 0 for h in hours) or max(hours) <= 0:
        raise ValueError("Weekly history must contain positive hours and no invalid values")
    if not estimates or iterations <= 0:
        raise ValueError("Expected estimates and positive iterations")
    rng = random.Random(seed)
    counts = Counter()
    efforts = []
    for _ in range(iterations):
        required = sum(rng.triangular(o, p, m) for o, m, p in estimates)
        efforts.append(required)
        available = 0.0
        weeks = 0
        while available < required:
            available += rng.choice(hours)
            weeks += 1
        counts[weeks] += 1
    cumulative = 0
    distribution = []
    for weeks in range(1, max(counts) + 1):
        count = counts[weeks]
        cumulative += count
        distribution.append((weeks, count, count / iterations, cumulative / iterations))
    def quantile(q):
        return next(w for w, _, _, cdf in distribution if cdf >= q)
    return distribution, (mean(efforts), sum(w * n for w, n in counts.items()) / iterations,
                          quantile(.5), quantile(.8), quantile(.9))


def render_csv(header, rows):
    import io
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return out.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare regenerated CSVs with committed results")
    args = parser.parse_args()
    estimates, history = load_inputs(HERE.parent)
    scenarios = {
        "complete_weeks": [r for r in history if r[0] + timedelta(days=7) <= CUTOFF],
        "include_partial_week": history,
    }
    dist_rows, summaries = [], []
    for name, weeks in scenarios.items():
        hours = [r[1] for r in weeks]
        dist, (effort, duration, p50, p80, p90) = simulate(estimates, hours)
        dist_rows.extend((name, w, n, f"{p:.5f}", f"{cdf:.5f}") for w, n, p, cdf in dist)
        summaries.append((name, ITERATIONS, SEED, len(estimates), len(weeks),
                          sum(r[2] for r in weeks), sum(r[3] for r in weeks),
                          f"{mean(hours):.5f}", f"{effort:.5f}", f"{duration:.5f}", p50, p80, p90))
        print(f"{name}: {hours}; mean effort={effort:.5f}; mean weeks={duration:.5f}; P50={p50}; P80={p80}; P90={p90}")
    outputs = {
        "distribution.csv": render_csv(["scenario", "weeks", "count", "probability", "cumulative_probability"], dist_rows),
        "summary.csv": render_csv(["scenario", "iterations", "seed", "tasks", "history_weeks", "known_effort_issues",
                                   "missing_effort_issues", "mean_recorded_hours_per_week", "mean_required_hours",
                                   "mean_weeks", "median_weeks", "p80_weeks", "p90_weeks"], summaries),
    }
    for filename, content in outputs.items():
        path = HERE / filename
        if args.check:
            if path.read_text(encoding="utf-8") != content:
                raise SystemExit(f"Stale results: {filename}")
        else:
            path.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
