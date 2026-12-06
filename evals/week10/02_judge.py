"""Block 2: a judge, validated against labels you wrote first.

Three steps, in this order, and the order is the argument:

  1. label     twelve cases by hand, before any judge runs
  2. judge     score the same twelve
  3. sweep     vary the threshold and watch agreement move

Step 3 is the one that matters. A judge is not a model, it is a model AND a
threshold, and reporting the first without the second describes half an
instrument.

    python 02_judge.py              # live, over actual application traces
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

import judge as J  # noqa: E402
from loader import load_goldset, load_traces  # noqa: E402

from project.trace import write_json  # noqa: E402

SWEEP = [0.15, 0.25, 0.35, 0.45, 0.50, 0.55, 0.65, 0.75, 0.85]


def collect() -> dict[str, J.Judgment]:
    app_traces = load_traces(source="app")
    if not app_traces:
        print("No application traces found. Run the app batch first.")
        sys.exit(1)

    goldset = {case["case_id"]: case for case in load_goldset()}
    latest = {}
    for trace in app_traces:
        latest[trace["case_id"]] = trace

    matching = sorted(latest.keys() & goldset.keys())
    if not matching:
        app_ids = ", ".join(sorted(latest))
        raise SystemExit(
            "No application trace case IDs match artifacts/goldset.json, so "
            "nothing was judged.\n"
            f"Found app case IDs: {app_ids}\n"
            "Run `python -m app.run --batch` to evaluate the app on the "
            "gold-set cases, then rerun this script."
        )
    unmatched = sorted(latest.keys() - goldset.keys())
    if unmatched:
        print(f"Skipping {len(unmatched)} app trace(s) without gold-set "
              f"cases: {', '.join(unmatched)}")

    metric = J.build_metric()
    judgments = {}
    for case_id in matching:
        trace = latest[case_id]
        case = goldset[case_id]
        labelled = J.Labelled(
            case_id=case_id,
            question=trace["input"],
            expected=json.dumps(case["expected"], sort_keys=True),
            actual=trace.get("output") or "",
            human="pass",
            why=case["expected_behavior"],
        )
        judgment = J.judge_one(metric, labelled)
        judgments[case_id] = judgment
        print(f"  {case_id} {judgment.verdict:<5} "
              f"{judgment.score:.2f} ({judgment.seconds}s)", flush=True)
    return judgments


def main() -> int:
    judgments = collect()

    print(f"\nACTUAL APPLICATION JUDGE, threshold {J.THRESHOLD}\n")
    print(f"{'case':<12}{'verdict':>9}{'score':>7}")
    print("-" * 30)
    for case_id, judgment in judgments.items():
        print(f"{case_id:<12}{judgment.verdict:>9}{judgment.score:>7.2f}")

    print(f"\nTHE ACTUAL APPLICATION AT OTHER THRESHOLDS\n")
    print(f"{'threshold':>10}{'pass':>8}{'fail':>8}")
    print("-" * 27)
    sweep_rows = []
    for threshold in SWEEP:
        passed = sum(j.score >= threshold for j in judgments.values())
        failed = len(judgments) - passed
        sweep_rows.append({"threshold": threshold, "pass": passed, "fail": failed})
        print(f"{threshold:>10.2f}{passed:>8}{failed:>8}")

    total = sum(j.seconds for j in judgments.values())
    print(f"\ncost: {total:.0f}s for {len(judgments)} cases")

    rows = [
        {"case_id": case_id, "score": judgment.score,
         "verdict": judgment.verdict, "reason": judgment.reason,
         "seconds": judgment.seconds}
        for case_id, judgment in judgments.items()
    ]
    write_json(str(REPO / "artifacts" / "week10_judge.json"),
               {"threshold": J.THRESHOLD, "rows": rows, "sweep": sweep_rows})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
