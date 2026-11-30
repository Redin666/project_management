"""Validate P5-03 requirements and regenerate the derived resource matrix."""
import argparse
import ast
import csv
import io
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROLES = ("backend", "frontend", "qa_devops")


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def build():
    resources = read(BASE / "resources/resources.csv")
    capacity = {r["resource_type"]: int(r["capacity"]) for r in resources}
    if len(resources) != len(ROLES) or set(capacity) != set(ROLES) or any(v <= 0 for v in capacity.values()):
        raise ValueError("Invalid resource capacity")
    # Parse scheduler constants without executing its scheduling/search code.
    tree = ast.parse((BASE / "heuristics/scheduler.py").read_text(encoding="utf-8"))
    constants = [ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == "CAPACITY" for t in n.targets)]
    if constants != [capacity]:
        raise ValueError("Scheduler capacity differs from resources.csv")
    tasks = read(BASE / "project-decomposition/tasks.csv")
    ids = [t["id"] for t in tasks]
    if len(ids) != 22 or set(ids) != {f"T{i:02d}" for i in range(1, 23)}:
        raise ValueError("Expected 22 unique work IDs")
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["id", "duration_days", *ROLES, *(r + "_person_days" for r in ROLES),
                     "total_person_days", "total_person_hours"])
    totals = [0] * len(ROLES)
    durations = 0
    for task in sorted(tasks, key=lambda t: t["id"]):
        duration = int(task["duration_days"])
        demand = [int(task[r]) for r in ROLES]
        if duration <= 0 or not any(demand) or any(not 0 <= a <= capacity[r] for r, a in zip(ROLES, demand)):
            raise ValueError(f"Invalid requirements: {task['id']}")
        efforts = [duration * a for a in demand]
        total = sum(efforts)
        writer.writerow([task["id"], duration, *demand, *efforts, total, total * 8])
        durations += duration
        totals = [a + b for a, b in zip(totals, efforts)]
    print(f"Tasks: {len(tasks)}; sum of durations: {durations}; person-days by role: {dict(zip(ROLES, totals))}")
    print(f"Total person-days: {sum(totals)}; total person-hours: {sum(totals)*8}")
    return out.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the committed matrix without writing")
    args = parser.parse_args()
    content = build()
    target = HERE / "resource-matrix.csv"
    if args.check:
        if target.read_text(encoding="utf-8") != content:
            raise SystemExit("Resource matrix is stale")
        print("Resource matrix matches inputs")
    else:
        target.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
