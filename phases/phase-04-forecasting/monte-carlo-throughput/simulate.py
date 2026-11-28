"""P4-04: forecast ten Phase 5 work packages from historical throughput."""
import csv
import random
from collections import Counter
from pathlib import Path
from datetime import date, timedelta

HERE = Path(__file__).resolve().parent
SEED = 42
ITERATIONS = 100_000
CUTOFF = date(2026, 11, 18)

def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))

def simulate(throughput, tasks):
    if not throughput or min(throughput) < 0 or max(throughput) == 0:
        raise ValueError("Invalid throughput history")
    if tasks <= 0:
        raise ValueError("No work packages")
    rng = random.Random(SEED)
    counts = Counter()
    for _ in range(ITERATIONS):
        done = weeks = 0
        while done < tasks:
            done += rng.choice(throughput)
            weeks += 1
        counts[weeks] += 1
    cumulative = 0
    rows = []
    for weeks, count in sorted(counts.items()):
        cumulative += count
        rows.append((weeks, count, count / ITERATIONS, cumulative / ITERATIONS))
    assert cumulative == ITERATIONS
    def percentile(q):
        return next(w for w, _, _, cdf in rows if cdf >= q)
    return rows, {
        "mean": sum(w * n for w, n in counts.items()) / ITERATIONS,
        "median": percentile(.5),
        "p80": percentile(.8),
        "p90": percentile(.9),
    }

def main():
    packages = read_csv(HERE.parent / "decomposition" / "phase5-work-packages.csv")
    history = read_csv(HERE.parent / "history" / "weekly-history.csv")
    tasks = len({r["code"] for r in packages})
    assert tasks == len(packages) == 10
    # The final observation is a partial calendar week at the historical cutoff.
    complete = [int(r["completed_tasks"]) for r in history
                if date.fromisoformat(r["week_start"]) + timedelta(days=7) <= CUTOFF]
    all_weeks = [int(r["completed_tasks"]) for r in history]
    rows, result = simulate(complete, tasks)
    _, sensitivity = simulate(all_weeks, tasks)
    with (HERE / "distribution.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["weeks", "count", "probability", "cumulative_probability"])
        writer.writerows((w, n, f"{p:.5f}", f"{cdf:.5f}") for w,n,p,cdf in rows)
    print("history =", complete, "tasks =", tasks, "iterations =", ITERATIONS, "seed =", SEED)
    print("primary =", result)
    print("sensitivity (partial week included) =", sensitivity)

if __name__ == "__main__":
    main()
