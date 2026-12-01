"""P5-10: capacity what-if on the P5-05 scheduler.

Re-runs all 12 P5-05 priority rules with one extra specialist of each type and
records the best makespan. The P5-05 scheduler code is reused as is; only the
capacity table is replaced. Standard library only.

    python3 what_if.py           # rewrite capacity-what-if.csv
    python3 what_if.py --check   # verify the saved CSV is current
"""
import argparse
import csv
import io
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCHEDULER = HERE.parent / "heuristics" / "scheduler.py"
VARIANTS = [
    ("base", "План P5-02", {"backend": 2, "frontend": 1, "qa_devops": 1}),
    ("backend+1", "Третий Backend", {"backend": 3, "frontend": 1, "qa_devops": 1}),
    ("frontend+1", "Второй Frontend", {"backend": 2, "frontend": 2, "qa_devops": 1}),
    ("qa_devops+1", "Второй QA/DevOps", {"backend": 2, "frontend": 1, "qa_devops": 2}),
]


def load_scheduler():
    src = SCHEDULER.read_text(encoding="utf-8").replace('if __name__ == "__main__":', "if False:")
    env = {"__file__": str(SCHEDULER), "__name__": "p5_05_scheduler"}
    exec(compile(src, str(SCHEDULER), "exec"), env)
    return env


def build():
    rows = []
    for key, label, cap in VARIANTS:
        env = load_scheduler()
        env["CAPACITY"].clear()
        env["CAPACITY"].update(cap)
        res = {h: env["schedule"](env["order_for"](h))[0] for h in env["heuristics"]}
        best = min(res.values())
        rows.append([key, label, cap["backend"], cap["frontend"], cap["qa_devops"],
                     sum(cap.values()), best, ";".join(h for h in env["heuristics"] if res[h] == best)])
    base = rows[0][6]
    for r in rows:
        r.insert(7, r[6] - base)
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["variant", "label", "backend", "frontend", "qa_devops", "fte",
                "best_makespan_days", "delta_days", "best_rules"])
    w.writerows(rows)
    return out.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    txt = build()
    path = HERE / "capacity-what-if.csv"
    if a.check:
        if not path.exists() or path.read_text(encoding="utf-8").replace("\r\n", "\n") != txt:
            sys.exit("capacity-what-if.csv устарел")
        print("OK")
        return
    path.write_text(txt, encoding="utf-8", newline="\n")
    print(txt)


if __name__ == "__main__":
    main()
