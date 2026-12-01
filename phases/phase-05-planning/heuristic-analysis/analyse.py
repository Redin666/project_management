"""P5-06: analysis of the deterministic priority-rule schedules produced by P5-05.

Reads the P5-05 schedules and the P5-01/P5-04 network, and explains each makespan:
which development task gates the start of integration testing T19, how far tasks
slip past their unconstrained early start, and how busy each resource is.
Standard library only.

    python3 analyse.py            # rewrite heuristic-analysis.csv / task-delays.csv
    python3 analyse.py --check    # verify the saved CSV files are current
    python3 analyse.py --xlsx     # also write the Excel workbook (needs openpyxl)
"""
import argparse
import csv
import io
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROLES = ("backend", "frontend", "qa_devops")
GATE = "T19"  # integration testing: waits for all 11 development tasks
FAMILY = {
    "SLK": "сетевой резерв", "FREE": "сетевой резерв", "LST": "сетевой резерв",
    "LFT": "сетевой резерв", "LSTLFT": "сетевой резерв",
    "GRPW": "размер работы", "LPT": "размер работы", "MIS": "структура сети",
    "GRD": "ресурсоёмкость", "GRWC": "ресурсоёмкость", "GCRWC": "ресурсоёмкость",
    "ROT": "ресурсоёмкость",
}


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def render(header, rows):
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return out.getvalue()


def build():
    tasks = {r["id"]: r for r in read(BASE / "project-decomposition/tasks.csv")}
    cpm = {r["id"]: r for r in read(BASE / "precedence/precedence.csv")}
    results = {r["heuristic"]: int(r["makespan_days"])
               for r in read(BASE / "heuristics/heuristic-results.csv")}
    sched = {}
    for r in read(BASE / "heuristics/heuristic-schedules.csv"):
        sched.setdefault(r["heuristic"], {})[r["task"]] = (int(r["start_day"]), int(r["finish_day"]))

    lower = max(int(c["early_finish"]) for c in cpm.values())
    best = min(results.values())
    preds = {t: [p for p in tasks[t]["predecessors"].split(";") if p] for t in tasks}
    tail = sum(int(tasks[t]["duration_days"]) for t in ("T19", "T20", "T21", "T22"))

    summary, delays = [], []
    for h, s in sched.items():
        ms = max(f for _, f in s.values())
        if ms != results[h]:
            raise SystemExit(f"{h}: makespan {ms} != heuristic-results.csv {results[h]}")
        gate_pred = max(preds[GATE], key=lambda p: (s[p][1], p))
        slips = {t: s[t][0] - int(cpm[t]["early_start"]) for t in tasks}
        crit = [t for t in tasks if cpm[t]["critical"] == "1"]
        load = {}
        for role in ROLES:
            used = sum(int(tasks[t][role]) * int(tasks[t]["duration_days"]) for t in tasks)
            cap = {"backend": 2, "frontend": 1, "qa_devops": 1}[role]
            load[role] = used / (cap * ms)
        worst = max(slips, key=lambda t: (slips[t], t))
        summary.append([
            h, FAMILY[h], ms, ms - lower, ms - best, s[GATE][0], gate_pred, s[gate_pred][1],
            sum(slips[t] for t in crit), worst, slips[worst],
            f"{sum(slips.values()) / len(slips):.2f}",
            f"{load['backend']:.3f}", f"{load['frontend']:.3f}", f"{load['qa_devops']:.3f}",
        ])
        for t in sorted(tasks):
            delays.append([h, t, cpm[t]["early_start"], s[t][0], slips[t], cpm[t]["total_float"],
                           max(0, slips[t] - int(cpm[t]["total_float"]))])
        if s[GATE][0] + tail != ms:
            raise SystemExit(f"{h}: makespan is not T19 start + {tail}")
    summary.sort(key=lambda r: (r[2], r[0]))
    head_s = ["heuristic", "family", "makespan_days", "over_lower_bound", "over_best",
              "t19_start", "t19_gating_task", "gating_finish", "critical_path_slip_days",
              "max_slip_task", "max_slip_days", "mean_slip_days",
              "util_backend", "util_frontend", "util_qa_devops"]
    head_d = ["heuristic", "task", "early_start", "scheduled_start", "slip_days",
              "total_float", "slip_beyond_float"]
    return {"heuristic-analysis.csv": render(head_s, summary),
            "task-delays.csv": render(head_d, delays)}, (head_s, summary, head_d, delays)


def write_xlsx(tables):
    from openpyxl import Workbook
    from openpyxl.styles import Font
    head_s, summary, head_d, delays = tables
    wb = Workbook()
    ws = wb.active
    ws.title = "Сводка"
    ws.append(head_s)
    for r in summary:
        ws.append([float(x) if isinstance(x, str) and x.replace(".", "", 1).isdigit() else x for x in r])
    ws2 = wb.create_sheet("Сдвиги работ")
    ws2.append(head_d)
    for r in delays:
        ws2.append([int(x) if isinstance(x, str) and x.isdigit() else x for x in r])
    for sh in (ws, ws2):
        for c in sh[1]:
            c.font = Font(bold=True)
        sh.freeze_panes = "A2"
    wb.save(HERE / "P5-06_Анализ_эвристик.xlsx")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--xlsx", action="store_true")
    a = ap.parse_args()
    files, tables = build()
    if a.check:
        stale = [n for n, txt in files.items()
                 if not (HERE / n).exists() or (HERE / n).read_text(encoding="utf-8").replace("\r\n", "\n") != txt]
        if stale:
            sys.exit("Устарели: " + ", ".join(stale))
        print("OK: CSV соответствуют расписаниям P5-05")
        return
    for n, txt in files.items():
        (HERE / n).write_text(txt, encoding="utf-8", newline="\n")
    if a.xlsx:
        write_xlsx(tables)
    print(files["heuristic-analysis.csv"])


if __name__ == "__main__":
    main()
