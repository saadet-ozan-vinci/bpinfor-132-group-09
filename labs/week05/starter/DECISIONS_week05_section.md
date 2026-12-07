# Week 5: a planner, an executor, and a second agent

Copy this into your `DECISIONS.md` and fill it in.

---

## Week 5

**Run conditions.** model: ollama:qwen2.5:7b | framework: Pydantic AI v2.57.0 |
runs per architecture: 3 | served locally | date: 2026-12-07 |
table from: my own runs

### 1. The plan schema

What I tried first, and what happened:

    The planner initially produced unreliable or malformed structured output that failed schema parsing due to inconsistent
    formatting from the model.

What I shipped, and why it is shaped that way:

    I shipped a flat plan schema (list[str]) backed by few-shot prompting. The few-shot examples ground the model's syntax
    and constrain the output format directly, avoiding parsing failures without adding complex schema validation layers.

### 2. The validator

| check | what it catches |
|---|---|
| step count range (2 to 6) | Too-short plans or runaway loops with too many steps |
| suspected file validation | Hallucinated file paths not present in the repository |
| verification step presence | Plans that propose edits without mentioning a test or verification step |

On a failed check, my system logs the validation result and falls back to the known `discounts.py` file. This lets execution continue when the plan is invalid.

### 3. The three-way table

| architecture | green | tokens (mean) | seconds (mean) |
|---|---:|---:|---:|
| A baseline | 2/3 | 27748 | 352.6 |
| B planner | 0/3 | 1998 | 53.2 |
| C planner + reviewer | 1/3 | 1935 | 71.7 |

### 4. Why the baseline fails

In the baseline, the model decides each step in a free-form tool loop. The planner architectures constrain the workflow to a plan and a structured fix proposal. They used fewer tokens and ran faster in my runs, but they were not more reliable: A was green 2/3 times, B 0/3, and C 1/3.

### 5. The reviewer

Verdicts across my runs: 2 approve, 0 reject, 1 no verdict because the fixer failed.

I would choose C over B for further testing, but I would not ship either yet. C was green once and B was not green, but neither was reliably green across all three runs.

Compared with B, C used 63 fewer tokens but took 18.5 more seconds per run.

The case where it would earn its cost:

The reviewer would earn its cost if it caught a change that passes the current tests but is still wrong—for example, changing the discount start time from 20:00 to 19:00, which would incorrectly give the discount to 19:00 bookings.

### 6. What my verifier cannot catch

The test suite only verifies cases that have been tested. A change could pass every existing test but still fail to meet an unstated requirement or behave incorrectly in an untested situation.

### Deferred

Nothing.