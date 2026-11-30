"""P5-07: reproducible random priority search using the P5-05 scheduler."""
import sys
from pathlib import Path
from collections import Counter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "heuristics"))
from scheduler import tasks, heuristics, schedule, order_for, write_csv

def main():
    seed = 42
    state = seed
    counts = Counter()
    best = None
    for k in range(1, 5001):
        order = list(tasks)
        for j in range(len(order)-1, 0, -1):
            state = (1664525 * state + 1013904223) % 2**32
            idx = (state * (j+1)) // 2**32
            order[j], order[idx] = order[idx], order[j]
        m,s,e = schedule(order)
        counts[m] += 1
        if best is None or m < best[0]:
            best = (m,k,order[:],s,e)
    det = min(((h,schedule(order_for(h))) for h in heuristics), key=lambda x:x[1][0])
    name,(m,s,e) = det
    if best[0] < m:
        name = "random"
        m,_,_,s,e = best
    write_csv(HERE / "random-distribution.csv", ["makespan_days","count"], sorted(counts.items()))
    write_csv(HERE / "best-random-order.csv", ["rank","task"], enumerate(best[2],1))
    write_csv(HERE / "selected-schedule.csv", ["task","start_day","finish_day"], [(i,s[i],e[i]) for i in tasks])
    write_csv(HERE / "search-summary.csv", ["seed","iterations","best_random_days","first_best_iteration","selected","selected_days"], [(seed,5000,best[0],best[1],name,m)])
    print("Selected:",name,m,"days; best random:",best[0])

if __name__ == "__main__":
    main()
