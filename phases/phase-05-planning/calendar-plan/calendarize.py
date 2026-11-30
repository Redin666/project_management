"""P5-08: convert the selected RCPSP schedule to the five-day 8/40 calendar."""
import argparse
import csv
import io
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
START = date(2026, 11, 23)
ROLES = ("backend", "frontend", "qa_devops")


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def render(header, rows):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return out.getvalue()


def workdays(start, count):
    if start.weekday() >= 5 or count <= 0:
        raise ValueError("Expected a weekday start and positive makespan")
    days = []
    while len(days) < count:
        if start.weekday() < 5:
            days.append(start.isoformat())
        start += timedelta(days=1)
    return days


def build():
    raw = read(BASE / "project-decomposition/tasks.csv")
    tasks = {r["id"]: r for r in raw}
    selected = read(BASE / "random-search/selected-schedule.csv")
    intervals = {r["task"]: (int(r["start_day"]), int(r["finish_day"])) for r in selected}
    if len(raw) != 22 or len(selected) != 22 or len(tasks) != 22 or set(tasks) != set(intervals):
        raise ValueError("Expected the same 22 unique tasks")
    resources = read(BASE / "resources/resources.csv")
    capacity = {r["resource_type"]: int(r["capacity"]) for r in resources}
    if len(resources) != 3 or set(capacity) != set(ROLES) or any(v <= 0 for v in capacity.values()):
        raise ValueError("Invalid resource capacities")

    horizon = max(e for s, e in intervals.values())
    days = workdays(START, horizon)
    usage = {r: [0] * horizon for r in ROLES}
    stage_tasks = {}
    edges = 0
    effort = 0
    for tid, task in tasks.items():
        s, e = intervals[tid]
        duration = int(task["duration_days"])
        if not 0 <= s < e <= horizon or e - s != duration:
            raise ValueError(f"Invalid duration or interval: {tid}")
        for pred in filter(None, task["predecessors"].split(";")):
            if pred not in intervals or intervals[pred][1] > s:
                raise ValueError(f"Precedence violation: {pred} -> {tid}")
            edges += 1
        demand = {r: int(task[r]) for r in ROLES}
        if not any(demand.values()) or any(not 0 <= demand[r] <= capacity[r] for r in ROLES):
            raise ValueError(f"Invalid resource demand: {tid}")
        for r in ROLES:
            for d in range(s, e):
                usage[r][d] += demand[r]
                if usage[r][d] > capacity[r]:
                    raise ValueError(f"Capacity exceeded: {r}, day {d}")
        hours = duration * sum(demand.values()) * 8
        effort += hours
        stage_tasks.setdefault(task["stage"], []).append((s, e, hours))

    schedule = render(["id", "start_workday", "finish_workday", "start_date", "finish_date"],
                      [(tid, s, e, days[s], days[e - 1]) for tid, (s, e) in sorted(intervals.items())])
    stage_rows = []
    for stage, group in stage_tasks.items():
        s, e = min(x[0] for x in group), max(x[1] for x in group)
        stage_rows.append((stage, len(group), s, e, days[s], days[e - 1], e - s,
                           sum(x[2] for x in group)))
    stages = render(["stage", "task_count", "start_workday", "finish_workday", "start_date",
                     "finish_date", "span_workdays", "person_hours"], stage_rows)
    print(f"Tasks: {len(tasks)}; precedence links: {edges}; stages: {len(stage_rows)}")
    print(f"Start: {days[0]}; finish: {days[-1]}; workdays: {horizon}; person-hours: {effort}")
    print("Peak usage:", {r: max(usage[r]) for r in ROLES})
    return {"schedule.csv": schedule, "stage-schedule.csv": stages}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify CSVs without writing")
    args = parser.parse_args()
    for name, content in build().items():
        path = HERE / name
        if args.check:
            if path.read_text(encoding="utf-8") != content:
                raise SystemExit(f"Stale calendar: {name}")
            print(f"{name}: OK")
        else:
            path.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
