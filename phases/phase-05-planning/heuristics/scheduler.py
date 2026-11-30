import csv
from collections import defaultdict, deque
from pathlib import Path

BASE = Path(__file__).resolve().parent
TASKS_FILE = BASE.parent / "project-decomposition" / "tasks.csv"
with (BASE.parent / "resources" / "resources.csv").open(encoding="utf-8") as f:
    CAPACITY = {r["resource_type"]: int(r["capacity"]) for r in csv.DictReader(f)}

with TASKS_FILE.open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

tasks = {}
for r in rows:
    r["duration_days"] = int(r["duration_days"])
    for k in CAPACITY:
        r[k] = int(r[k])
    r["predecessors"] = [x for x in r["predecessors"].split(";") if x]
    tasks[r["id"]] = r

succ = defaultdict(list)
indegree = {}
for tid, t in tasks.items():
    indegree[tid] = len(t["predecessors"])
    for p in t["predecessors"]:
        succ[p].append(tid)

q = deque([i for i, d in indegree.items() if d == 0])
topo = []
while q:
    x = q.popleft()
    topo.append(x)
    for y in succ[x]:
        indegree[y] -= 1
        if indegree[y] == 0:
            q.append(y)

assert len(topo) == len(tasks) == 22, "Invalid dependency graph"
assert all(0 <= t[r] <= CAPACITY[r] for t in tasks.values() for r in CAPACITY)
ES, EF = {}, {}
for i in topo:
    ES[i] = max((EF[p] for p in tasks[i]["predecessors"]), default=0)
    EF[i] = ES[i] + tasks[i]["duration_days"]

critical_lb = max(EF.values())

LF, LS = {}, {}
for i in reversed(topo):
    LF[i] = min((LS[s] for s in succ[i]), default=critical_lb)
    LS[i] = LF[i] - tasks[i]["duration_days"]

slk = {i: LS[i] - ES[i] for i in tasks}
free = {
    i: min((ES[s] for s in succ[i]), default=critical_lb) - EF[i]
    for i in tasks
}
grpw = {
    i: tasks[i]["duration_days"] + sum(tasks[s]["duration_days"] for s in succ[i])
    for i in tasks
}
mis = {i: len(succ[i]) for i in tasks}
grwc = {i: sum(tasks[i][r] for r in CAPACITY) for i in tasks}
grd = {i: tasks[i]["duration_days"] * grwc[i] for i in tasks}
gcrwc = {i: grwc[i] + sum(grwc[s] for s in succ[i]) for i in tasks}
rot = {
    i: sum(tasks[i][r] / CAPACITY[r] for r in CAPACITY) / tasks[i]["duration_days"]
    for i in tasks
}

def order_for(name):
    if name == "SLK": data, reverse = slk, False
    elif name == "FREE": data, reverse = free, False
    elif name == "LST": data, reverse = LS, False
    elif name == "LFT": data, reverse = LF, False
    elif name == "LSTLFT": data, reverse = {i: LS[i] + LF[i] for i in tasks}, False
    elif name == "GRPW": data, reverse = grpw, True
    elif name == "LPT": data, reverse = {i: tasks[i]["duration_days"] for i in tasks}, True
    elif name == "MIS": data, reverse = mis, True
    elif name == "GRD": data, reverse = grd, True
    elif name == "GRWC": data, reverse = grwc, True
    elif name == "GCRWC": data, reverse = gcrwc, True
    elif name == "ROT": data, reverse = rot, True
    else: raise ValueError(name)
    return sorted(tasks, key=lambda i: (data[i], i), reverse=reverse)

def schedule(order):
    horizon = sum(t["duration_days"] for t in tasks.values())
    usage = {r: [0] * horizon for r in CAPACITY}
    start, finish = {}, {}
    done = set()
    rank = {tid: pos for pos, tid in enumerate(order)}

    while len(done) < len(tasks):
        eligible = [
            i for i in tasks
            if i not in done and all(p in done for p in tasks[i]["predecessors"])
        ]
        tid = min(eligible, key=lambda x: rank[x])
        s = max((finish[p] for p in tasks[tid]["predecessors"]), default=0)
        d = tasks[tid]["duration_days"]

        while True:
            feasible = all(
                all(usage[r][day] + tasks[tid][r] <= CAPACITY[r] for r in CAPACITY)
                for day in range(s, s + d)
            )
            if feasible:
                break
            s += 1

        start[tid] = s
        finish[tid] = s + d
        for day in range(s, s + d):
            for r in CAPACITY:
                usage[r][day] += tasks[tid][r]
        done.add(tid)

    assert set(start) == set(finish) == set(tasks)
    assert all(finish[i] - start[i] == tasks[i]["duration_days"] for i in tasks)
    assert all(finish[p] <= start[i] for i in tasks for p in tasks[i]["predecessors"])
    assert all(0 <= v <= CAPACITY[r] for r in CAPACITY for v in usage[r])
    return max(finish.values()), start, finish

heuristics = ["SLK","FREE","LST","LFT","LSTLFT","GRPW","LPT","MIS","GRD","GRWC","GCRWC","ROT"]
def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)

def run():
    results = []
    schedules = []
    for h in heuristics:
        m, s, e = schedule(order_for(h))
        results.append((h, m))
        schedules.extend((h, i, s[i], e[i]) for i in tasks)
    write_csv(BASE / "heuristic-results.csv", ["heuristic", "makespan_days"], results)
    write_csv(BASE / "heuristic-schedules.csv", ["heuristic", "task", "start_day", "finish_day"], schedules)
    print("Critical path:", critical_lb)
    for row in results:
        print(*row)
    return results

if __name__ == "__main__":
    run()
