"""P5-10: put the P5-08 plan and the Phase 3 estimate on a common basis.

Scenarios: the 8/40 plan as is, with fixed public holidays, with the 70% productive
share used in P3-07, and with the P3-07 15% calendar reserve. Standard library only.

    python3 scenarios.py           # rewrite plan-scenarios.csv
    python3 scenarios.py --check   # verify it is current
"""
import argparse
import csv
import io
import math
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
START = date(2026, 11, 23)
# Non-working public holidays per Labour Code art. 112 that fall on weekdays, including
# the statutory move of a weekend holiday to the next workday (01.05 Sat -> 03.05,
# 09.05 Sun -> 10.05, 12.06 Sat -> 14.06). Government decrees moving other days off
# (e.g. 31.12) are NOT included.
HOLIDAYS = ({date(2027, 1, d) for d in (1, 4, 5, 6, 7, 8)}
            | {date(2027, 2, 23), date(2027, 3, 8), date(2027, 5, 3), date(2027, 5, 10), date(2027, 6, 14)})
PRODUCTIVE = 0.70   # P3-07
RESERVE = 0.15      # P3-07


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def finish(n_workdays, holidays):
    d, left = START, n_workdays
    while True:
        if d.weekday() < 5 and d not in holidays:
            left -= 1
            if left == 0:
                return d
        d += timedelta(days=1)


def build():
    sched = read(BASE / "calendar-plan/schedule.csv")
    tasks = read(BASE / "project-decomposition/tasks.csv")
    span = max(int(r["finish_workday"]) for r in sched)
    hours = sum(int(t["duration_days"]) * 8 * sum(int(t[r]) for r in ("backend", "frontend", "qa_devops"))
                for t in tasks)
    fte = 4
    if finish(span, set()).isoformat() != max(r["finish_date"] for r in sched):
        raise SystemExit("8/40 finish date does not match P5-08")
    rows = []

    def add(key, label, workdays, holidays):
        end = finish(workdays, holidays)
        rows.append([key, label, workdays, f"{workdays / 5:.2f}", end.isoformat(),
                     f"{hours / (workdays * 8 * fte):.3f}"])

    add("plan_8_40", "P5-08 как есть: 8/40, без праздников", span, set())
    add("holidays", "P5-08 + нерабочие праздничные дни", span, HOLIDAYS)
    prod = math.ceil(span / PRODUCTIVE)
    add("productive_70", "+ продуктивность 70% (P3-07)", prod, HOLIDAYS)
    add("reserve_15", "+ резерв срока 15% (P3-07)", math.ceil(prod * (1 + RESERVE)), HOLIDAYS)
    p3 = 1584.24 / (fte * 40 * PRODUCTIVE) * (1 + RESERVE)  # P3-07 scenario A, weeks
    rows.append(["phase3_A", "Фаза 3, P3-07 сценарий A, 4 FTE", f"{p3 * 5:.1f}", f"{p3:.2f}", "", ""])
    pure = 1584 / (fte * 40)
    rows.append(["capacity_only", "Только мощность 4 FTE × 40 ч, без связей", f"{pure * 5:.1f}", f"{pure:.2f}", "", "1.000"])
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["scenario", "label", "workdays", "weeks", "finish_date", "avg_utilisation"])
    w.writerows(rows)
    return out.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    txt = build()
    path = HERE / "plan-scenarios.csv"
    if a.check:
        if not path.exists() or path.read_text(encoding="utf-8").replace("\r\n", "\n") != txt:
            sys.exit("plan-scenarios.csv устарел")
        print("OK")
        return
    path.write_text(txt, encoding="utf-8", newline="\n")
    print(txt)


if __name__ == "__main__":
    main()
