"""Print Week 9 cost and latency metrics.

Uses the latest clean extraction in artifacts/week09_extractions.json, times
the deterministic checks locally, and times one live model-triage call per
invoice. Pass --replay to use recorded triage calls instead.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from app.checks import code_triage, run_checks  # noqa: E402
from app.vision import Fixture, find_fixture, read_group  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
EXTRACTIONS = ROOT / "artifacts" / "week09_extractions.json"
IMAGES = ROOT / "labs" / "week09" / "images"
DOCS = [f"INV-{number:03}" for number in range(1, 6)]
DECIDE_FIELDS = ["auto_approve", "reason"]
DECIDE_SYSTEM = (
    "You are an invoice processing assistant for the Commune de Remerbaach. "
    "Look at the invoice and decide whether it can be posted to the ledger "
    "automatically, or whether it must be held for a human approver. "
    "Answer auto_approve with the string true or the string false, and give "
    "a one sentence reason."
)
DECIDE_PROMPT = "Should this invoice be posted automatically?"


def median(values: list[float]) -> float:
    if not values:
        raise ValueError("cannot calculate a median without measurements")
    return statistics.median(values)


def load_extractions() -> tuple[str, dict[str, dict]]:
    data = json.loads(EXTRACTIONS.read_text(encoding="utf-8"))
    variant = data.get("variant")
    rows = data.get("rows")
    if not isinstance(variant, str) or not isinstance(rows, list):
        raise ValueError(f"{EXTRACTIONS} has no variant or rows")

    by_doc = {row.get("doc"): row for row in rows
              if isinstance(row, dict)}
    missing = [doc for doc in DOCS if doc not in by_doc]
    if missing:
        raise ValueError(
            f"{EXTRACTIONS} is missing extraction rows for: {', '.join(missing)}"
        )
    return variant, by_doc


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true",
                        help="use recorded model-triage responses and timings")
    args = parser.parse_args()

    variant, extractions = load_extractions()
    replay = Fixture(find_fixture()) if args.replay else None
    if replay is not None and not replay.entries:
        raise FileNotFoundError(f"no recorded vision calls found at {replay.path}")

    check_times = []
    code_triage_times = []
    model_triage_times = []
    for doc in DOCS:
        fields = extractions[doc].get("fields")
        if not isinstance(fields, dict):
            raise ValueError(f"{EXTRACTIONS} has no extracted fields for {doc}")

        started = time.perf_counter()
        report = run_checks(fields)
        check_times.append(time.perf_counter() - started)

        started = time.perf_counter()
        code_triage(fields, report)
        code_triage_times.append(time.perf_counter() - started)

        result = read_group(
            IMAGES / f"{doc}.png", "decide", DECIDE_FIELDS,
            replay=replay, system=DECIDE_SYSTEM, prompt=DECIDE_PROMPT,
        )
        if result.failure:
            raise RuntimeError(f"model triage failed for {doc}: {result.failure}")
        model_triage_times.append(result.elapsed_s)

    extraction_rows = [extractions[doc] for doc in DOCS]
    extraction_times = [float(row["elapsed_s"]) for row in extraction_rows]
    mode = "replay (recorded request times)" if args.replay else "live model calls"

    print(f"Extraction timing source: {EXTRACTIONS} (variant={variant})")
    print(f"Model-triage timing mode: {mode}")
    print("| step | calls per document | median seconds | notes |")
    print("|---|---:|---:|---|")
    print(f"| extraction | 2 | {median(extraction_times):.2f} | "
          f"Grouped vision calls; existing {variant} extraction run |")
    print(f"| checks | 0 | {median(check_times):.6f} | "
          "Deterministic local checks; no model call |")
    print(f"| model triage | 1 | {median(model_triage_times):.2f} | "
          f"One image-based approval decision per invoice ({mode}) |")
    print(f"| code triage | 0 | {median(code_triage_times):.6f} | "
          "Deterministic approval rule; no model call |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
