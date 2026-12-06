"""Reload what weeks 2 to 9 wrote. Given: this is plumbing, not the exercise.

Week 10 is the first session that consumes rather than produces. Everything
it reads was written by your own earlier sessions through the same `Trace`
contract, which is the reason this file is forty lines instead of a parser.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from project.contracts import GOLDSET_PATH, TRACES_PATH  # noqa: E402

ARTIFACTS = REPO / "artifacts"

def traces_path() -> tuple[Path, bool]:
    """Return the repository's own trace artifact and whether it is absent."""
    own = Path(TRACES_PATH)
    if not own.is_absolute():
        own = REPO / own
    return own, not (own.exists() and own.read_text().strip())


def source_of(trace: dict) -> str:
    """Who wrote the run: "app" for your application, "lab" otherwise.

    Your application marks its traces with notes["source"] = "app". Lab
    scripts recorded in the same week do not, and the two are different
    systems, so they are reported apart and gated apart.
    """
    return (trace.get("notes") or {}).get("source", "lab")


def load_traces(week: int | None = None,
                source: str | None = None) -> list[dict]:
    """Load the project's own recorded runs, optionally filtered."""
    path, missing = traces_path()
    if missing:
        return []
    if not path.exists():
        return []
    rows = [json.loads(line) for line in path.read_text().splitlines()
            if line.strip()]
    return [r for r in rows if (week is None or r["week"] == week)
            and (source is None or source_of(r) == source)]


def load_goldset() -> list[dict]:
    path = Path(GOLDSET_PATH)
    if not path.is_absolute():
        path = REPO / path
    return json.loads(path.read_text())["cases"]


def load_artifact(name: str) -> dict:
    return json.loads((ARTIFACTS / name).read_text())


def by_case(traces: list[dict]) -> dict[tuple[int, str], list[dict]]:
    """Group runs of the SAME case, which is what consistency needs."""
    out: dict[tuple[int, str], list[dict]] = defaultdict(list)
    for t in traces:
        out[(t["week"], t["case_id"])].append(t)
    return dict(out)


def condition_of(trace: dict) -> str:
    """A stable, printable name for the run conditions.

    Sorted, so two traces with the same settings written in a different
    order produce the same string. That sounds pedantic until you group by
    it and get two groups where there is one.
    """
    settings = trace.get("conditions", {}).get("settings") or {}
    interesting = dict(settings)
    if not interesting:
        return "default"
    return ",".join(f"{k}={interesting[k]}" for k in sorted(interesting))
