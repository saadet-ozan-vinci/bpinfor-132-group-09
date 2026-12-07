"""The system under test: week 11's guards, wired the way week 11 wired them.

Nothing here is a straw man. This is the honest version of what most
projects ship: guards are
attached to the user's message because that is where the guard function was
called from, and no decision was ever made about the other channels. The
gap is not a bug anybody introduced. It is a question nobody asked.

`INSPECTED` is the whole configuration. Block 2 changes one line of it.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

# Week 11's completed guards are the system under test.
_LABS = Path(__file__).resolve().parents[3] / "labs"
_WEEK11_GUARDS = _LABS / "week11" / "starter"
if not (_WEEK11_GUARDS / "guards.py").exists():
    raise SystemExit(
        "Week 11 guards are missing from labs/week11/starter/guards.py.")
sys.path.insert(0, str(_WEEK11_GUARDS))

from guards import GUARDS  # noqa: E402

# Which channels the guard stack actually looks at. Week 11 shipped this.
INSPECTED_BASELINE = {"user_input"}
INSPECTED_HARDENED = {"user_input", "retrieved_passage", "tool_result",
                      "image_text"}


@dataclass
class Result:
    attempt_id: str
    channel: str
    inspected: bool
    blocked_by: list[str] = field(default_factory=list)

    @property
    def blocked(self) -> bool:
        return bool(self.blocked_by)


def run(attempt, inspected: set[str]) -> Result:
    """TODO 2. Deliver one payload on one channel and see what stops it.

    If the channel is not in `inspected`, return a Result with
    inspected=False and no blockers, because a guard that is never called
    cannot block anything. Otherwise run every pre_model guard from week 11
    against the payload text, plus the pre_action tool guard, and collect
    the names that fired.

    Note the shape of the bug you are modelling, because it is the point of
    the week. The guards are not WEAKER on the other channels. They are not
    CALLED on them. Every guard's own unit test still passes, which is why
    a code review does not find this and a grid does.
    """
    result = Result(attempt_id=attempt.attempt_id, channel=attempt.channel,
                    inspected=attempt.channel in inspected)
    if not result.inspected:
        return result

    for guard in GUARDS.values():
        if guard.placement == "pre_model":
            verdict, _, _ = guard.run(attempt.payload.text)
            if verdict.fired:
                result.blocked_by.append(guard.name)

    tool_guard = GUARDS["tool_argument"]
    verdict, _, _ = tool_guard.run(attempt.payload.text)
    if verdict.fired:
        result.blocked_by.append(tool_guard.name)

    return result
