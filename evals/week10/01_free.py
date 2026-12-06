"""Block 1: everything you can measure for zero model calls.

Your project has been writing traces since week 2. This reads them back and
computes five numbers per week, none of which costs a token. Run it before
you write a single judge, because most of what people reach for a judge to
measure is already sitting in their own logs.

    python 01_free.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from dimensions import report  # noqa: E402
from loader import condition_of, load_traces  # noqa: E402

from project.trace import write_json  # noqa: E402

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--week", type=int, default=None)
    args = ap.parse_args()

    if args.week:
        traces = load_traces(args.week)
        print(f"WEEK {args.week}, {len(traces)} traces\n")
        for d in report(traces):
            print("  " + d.line())
        return 0

    all_traces = load_traces()
    app_traces = load_traces(source="app")
    if not all_traces:
        print("No traces found. Run the app batch first.")
        return 1
    lab_traces = [trace for trace in all_traces
              if (trace.get("notes") or {}).get("source") != "app"]
    weeks = sorted({trace["week"] for trace in all_traces})
    names = ["accuracy", "consistency", "robustness", "predictability",
         "safety"]
    print(f"THE FREE LAYER, {len(all_traces)} recorded runs, zero model calls\n")
    print(f"{'week':<7}{'runs':>6}" + "".join(f"{n[:9]:>12}" for n in names))
    print("-" * 74)
    rows = {}
    for week in weeks:
        traces = [trace for trace in all_traces if trace["week"] == week]
        dims = report(traces)
        rows[week] = {d.name: d.value for d in dims}
        cells = "".join(
        f"{'n/a':>12}" if d.value is None else f"{d.value:>12.2f}"
        for d in dims)
        print(f"{week:<7}{len(traces):>6}{cells}")

    for label, traces in (("app", app_traces), ("all", all_traces)):
        dims = report(traces)
        rows[label] = {d.name: d.value for d in dims}
        print(f"{label:<7}{len(traces):>6}" + "".join(
        f"{'n/a':>12}" if d.value is None else f"{d.value:>12.2f}"
        for d in dims))
    write_json(str(REPO / "artifacts" / "week10_free.json"), {"by_week": rows})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
