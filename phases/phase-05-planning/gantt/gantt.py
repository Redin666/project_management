"""P5-09: Gantt chart and resource-load profile for the P5-08 calendar plan.

Inputs (not modified): calendar-plan/schedule.csv, project-decomposition/tasks.csv,
resources/resources.csv. Outputs: gantt.svg, resource-load.csv, critical-chain.csv,
mermaid.md. Standard library only.

    python3 gantt.py           # rewrite outputs
    python3 gantt.py --check   # verify outputs are current
"""
import argparse
import csv
import io
import sys
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROLES = ("backend", "frontend", "qa_devops")
ROLE_LABEL = {"backend": "Backend", "frontend": "Frontend", "qa_devops": "QA / DevOps / аналитика"}
COLOR = {"backend": "#2f6db3", "frontend": "#d9822b", "qa_devops": "#3a9a5b", "mixed": "#7d58b3"}
STAGES = ["Анализ", "Проектирование", "Инфраструктура", "Разработка", "Безопасность",
          "Тестирование", "Стабилизация", "Релиз"]
MONTHS = ["янв", "фев", "мар", "апр", "май", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"]


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def csv_text(header, rows):
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return out.getvalue()


def load():
    tasks = {r["id"]: r for r in read(BASE / "project-decomposition/tasks.csv")}
    cap = {r["resource_type"]: int(r["capacity"]) for r in read(BASE / "resources/resources.csv")}
    sched = {r["id"]: r for r in read(BASE / "calendar-plan/schedule.csv")}
    if set(tasks) != set(sched):
        raise SystemExit("schedule.csv and tasks.csv list different tasks")
    for t in tasks.values():
        t["preds"] = [p for p in t["predecessors"].split(";") if p]
        t["need"] = {r: int(t[r]) for r in ROLES}
        s = sched[t["id"]]
        t["s"], t["f"] = int(s["start_workday"]), int(s["finish_workday"])
        t["sd"], t["fd"] = date.fromisoformat(s["start_date"]), date.fromisoformat(s["finish_date"])
        roles = [r for r in ROLES if t["need"][r]]
        t["role"] = roles[0] if len(roles) == 1 else "mixed"
    return tasks, cap


def workday_dates(start, n):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


def critical_chain(tasks):
    """Walk back from the last task: a precedence link or, failing that, a resource link
    (a task sharing a resource that finishes exactly when this one starts)."""
    cur = max(tasks.values(), key=lambda t: (t["f"], t["id"]))
    chain = [(cur["id"], "финиш проекта")]
    while cur["s"] > 0:
        prec = [tasks[p] for p in cur["preds"] if tasks[p]["f"] == cur["s"]]
        if prec:
            nxt, why = max(prec, key=lambda t: t["id"]), "предшествование"
        else:
            res = [t for t in tasks.values() if t["f"] == cur["s"]
                   and any(t["need"][r] and cur["need"][r] for r in ROLES)]
            if not res:
                break
            nxt = max(res, key=lambda t: t["id"])
            why = "ресурс " + "/".join(ROLE_LABEL[r] for r in ROLES if nxt["need"][r] and cur["need"][r])
        chain.append((nxt["id"], why))
        cur = nxt
    return list(reversed(chain))


def usage(tasks, horizon):
    u = {r: [0] * horizon for r in ROLES}
    for t in tasks.values():
        for d in range(t["s"], t["f"]):
            for r in ROLES:
                u[r][d] += t["need"][r]
    return u


def svg(tasks, cap, chain, use, days):
    crit = {c for c, _ in chain}
    horizon = len(days)
    left, top, dx, row = 330, 70, 9, 22
    order = sorted(tasks.values(), key=lambda t: (STAGES.index(t["stage"]), t["s"], t["id"]))
    gantt_h = row * len(order)
    load_top = top + gantt_h + 60
    lane = 46
    height = load_top + lane * len(ROLES) + 70
    width = left + dx * horizon + 90
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
         f'viewBox="0 0 {width} {height}" font-family="Segoe UI, Arial, sans-serif" font-size="12">',
         f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
         f'<text x="16" y="26" font-size="17" font-weight="600" fill="#1d2433">'
         f'Календарный план MVP — FREE, 89 рабочих дней, {days[0]:%d.%m.%Y}–{days[-1]:%d.%m.%Y}</text>',
         f'<text x="16" y="46" fill="#5b6473">Календарь 8/40, без праздников. Ширина столбца = 1 рабочий день; '
         f'вертикальные линии — понедельники.</text>']
    # week grid and labels
    for i, d in enumerate(days):
        x = left + i * dx
        if d.weekday() == 0:
            o.append(f'<line x1="{x}" y1="{top - 8}" x2="{x}" y2="{load_top + lane * len(ROLES)}" '
                     f'stroke="#e3e7ee" stroke-width="1"/>')
            o.append(f'<text x="{x + 2}" y="{top - 12}" font-size="10" fill="#5b6473">{d:%d.%m}</text>')
    # stage bands and task rows
    prev_stage = None
    for k, t in enumerate(order):
        y = top + k * row
        if t["stage"] != prev_stage:
            o.append(f'<line x1="16" y1="{y}" x2="{width - 16}" y2="{y}" stroke="#c9cfd9"/>')
            prev_stage = t["stage"]
        if k % 2:
            o.append(f'<rect x="16" y="{y}" width="{width - 32}" height="{row}" fill="#f6f8fb"/>')
        label = f'{t["id"]}  {t["name"]}'
        if len(label) > 44:
            label = label[:43] + "…"
        weight = ' font-weight="600"' if t["id"] in crit else ""
        o.append(f'<text x="20" y="{y + 15}" fill="#1d2433"{weight}>{escape(label)}</text>')
        x0, w = left + t["s"] * dx, (t["f"] - t["s"]) * dx
        stroke = ' stroke="#c0262d" stroke-width="2.5"' if t["id"] in crit else ""
        o.append(f'<rect x="{x0}" y="{y + 4}" width="{w}" height="{row - 8}" rx="3" '
                 f'fill="{COLOR[t["role"]]}"{stroke}><title>{escape(t["id"] + " " + t["name"])}: '
                 f'{t["sd"]:%d.%m.%Y}–{t["fd"]:%d.%m.%Y}, {t["f"] - t["s"]} раб. дн.</title></rect>')
        o.append(f'<text x="{x0 + w + 4}" y="{y + 15}" font-size="10" fill="#5b6473">'
                 f'{t["sd"]:%d.%m}–{t["fd"]:%d.%m}</text>')
    # stage labels on the right edge of the label column
    y = top + gantt_h
    o.append(f'<line x1="16" y1="{y}" x2="{width - 16}" y2="{y}" stroke="#c9cfd9"/>')
    # resource load
    o.append(f'<text x="16" y="{load_top - 18}" font-size="14" font-weight="600" fill="#1d2433">'
             f'Загрузка ресурсов по дням (занято / мощность)</text>')
    for j, r in enumerate(ROLES):
        y0 = load_top + j * lane
        o.append(f'<text x="20" y="{y0 + 26}" fill="#1d2433">{ROLE_LABEL[r]} (мощность {cap[r]})</text>')
        o.append(f'<rect x="{left}" y="{y0 + 4}" width="{dx * horizon}" height="{lane - 10}" fill="#f1f3f7"/>')
        for i in range(horizon):
            if use[r][i]:
                h = (lane - 10) * use[r][i] / cap[r]
                o.append(f'<rect x="{left + i * dx}" y="{y0 + lane - 6 - h:.1f}" width="{dx - 1}" '
                         f'height="{h:.1f}" fill="{COLOR[r]}"/>')
        busy = sum(use[r]) / (cap[r] * horizon)
        o.append(f'<text x="{left + dx * horizon + 4}" y="{y0 + 26}" font-size="10" fill="#5b6473">'
                 f'{busy:.0%}</text>')
    # legend
    ly = height - 26
    items = [("backend", "Backend"), ("frontend", "Frontend"), ("qa_devops", "QA / DevOps"),
             ("mixed", "Backend + Frontend (T21)")]
    x = 16
    for key, text in items:
        o.append(f'<rect x="{x}" y="{ly - 10}" width="14" height="12" rx="2" fill="{COLOR[key]}"/>')
        o.append(f'<text x="{x + 20}" y="{ly}" fill="#1d2433">{text}</text>')
        x += 40 + 8 * len(text)
    o.append(f'<rect x="{x}" y="{ly - 10}" width="14" height="12" rx="2" fill="#ffffff" '
             f'stroke="#c0262d" stroke-width="2.5"/>')
    o.append(f'<text x="{x + 20}" y="{ly}" fill="#1d2433">Критическая цепочка с учётом ресурсов</text>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


def mermaid(tasks, crit):
    lines = ["```mermaid", "gantt", "    title MVP — календарный план FREE (8/40)",
             "    dateFormat YYYY-MM-DD", "    axisFormat %d.%m", "    todayMarker off"]
    for st in STAGES:
        lines.append(f"    section {st}")
        for t in sorted((t for t in tasks.values() if t["stage"] == st), key=lambda t: (t["s"], t["id"])):
            tag = "crit, " if t["id"] in crit else ""
            end = t["fd"] + timedelta(days=1)
            name = t["name"].replace(":", " ")
            lines.append(f"    {t['id']} {name} :{tag}{t['id'].lower()}, {t['sd']}, {end}")
    lines.append("```")
    return "\n".join(lines) + "\n"


def build():
    tasks, cap = load()
    horizon = max(t["f"] for t in tasks.values())
    days = workday_dates(min(t["sd"] for t in tasks.values()), horizon)
    for t in tasks.values():
        if days[t["s"]] != t["sd"] or days[t["f"] - 1] != t["fd"]:
            raise SystemExit(f"{t['id']}: dates do not match the 8/40 calendar")
    use = usage(tasks, horizon)
    for r in ROLES:
        if max(use[r]) > cap[r]:
            raise SystemExit(f"{r}: capacity exceeded")
    chain = critical_chain(tasks)
    crit = {c for c, _ in chain}
    weeks = []
    for w in range(0, horizon, 5):
        span = range(w, min(w + 5, horizon))
        weeks.append([w // 5 + 1, days[span[0]].isoformat()] +
                     [f"{sum(use[r][d] for d in span) / (cap[r] * len(span)):.2f}" for r in ROLES])
    files = {
        "gantt.svg": svg(tasks, cap, chain, use, days),
        "mermaid.md": mermaid(tasks, crit),
        "critical-chain.csv": csv_text(
            ["order", "task", "start_date", "finish_date", "start_workday", "finish_workday", "link_to_next"],
            [[i + 1, c, tasks[c]["sd"], tasks[c]["fd"], tasks[c]["s"], tasks[c]["f"], why]
             for i, (c, why) in enumerate(chain)]),
        "resource-load.csv": csv_text(["week", "week_start"] + [f"util_{r}" for r in ROLES], weeks),
    }
    return files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    files = build()
    if a.check:
        stale = [n for n, txt in files.items() if not (HERE / n).exists()
                 or (HERE / n).read_text(encoding="utf-8").replace("\r\n", "\n") != txt]
        if stale:
            sys.exit("Устарели: " + ", ".join(stale))
        print("OK")
        return
    for n, txt in files.items():
        (HERE / n).write_text(txt, encoding="utf-8", newline="\n")
    print("Записано:", ", ".join(files))


if __name__ == "__main__":
    main()
