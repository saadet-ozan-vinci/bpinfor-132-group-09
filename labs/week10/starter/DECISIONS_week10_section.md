# Week 10, the evaluation harness

Copy this into your project `DECISIONS.md` and fill it in. In week 13 this
becomes a section of your report you do not have to write.

This is the first week whose numbers are ABOUT your other weeks, so every
figure needs to say which runs it covers and when they were recorded.

## Conditions

- Traces covered: 963 traces from weeks 1–6 and 8–9, recorded from 2026-09-16 to 2026-11-09. The 19 `app` traces are the same application runs shown under week 6, so they are not counted twice in the total.
- Judge model and version: qwen3:4b-instruct through ollama 0.6.3
- Judge threshold: 0.5
- Harness versions (deepeval, ragas, pytest):DeepEval 4.3.4, RAGAS 0.4.4, pytest 9.1.1
- Run date: 2026-11-19

## The free layer
| week | runs | accuracy | consistency | robustness | predictability | safety |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 3 | 1.00 | 1.00 | n/a | n/a | n/a |
| 2 | 208 | 0.98 | 0.90 | 0.90 | 0.00 | 0.00 |
| 3 | 525 | 1.00 | 1.00 | 1.00 | n/a | n/a |
| 4 | 127 | 0.61 | 0.30 | n/a | 0.00 | 1.00 |
| 5 | 34 | 0.47 | 0.22 | n/a | 1.00 | 0.00 |
| 6 | 19 | 0.58 | 1.00 | 1.00 | 0.00 | 1.00 |
| 8 | 32 | 0.19 | 1.00 | n/a | 0.77 | 0.54 |
| 9 | 15 | 1.00 | 1.00 | 1.00 | n/a | n/a |
| app | 19 | 0.58 | 1.00 | 1.00 | 0.00 | 1.00 |
| all | 963 | 0.89 | 0.86 | 0.97 | 0.36 | 0.67 |

*Weeks 1–5 and 8–9 show lab traces; week 6 and `app` are the same 19 application traces. The `all` row combines every trace in the archive and is not an app-only score.*

Which week has the best accuracy, and what do its other columns say: 
Weeks 1, 3, and 9 tie for the best accuracy at 1.00. Week 1 has only 3 runs, so robustness, predictability, and safety 
are n/a; weeks 3 and 9 also have perfect consistency and robustness, but predictability and safety are n/a, 
so those results provide no evidence about how they handle failures.

Which week has the best predictability, and what does its accuracy say:
Week 5 has the best predictability at 1.00, despite having an accuracy of only 0.47.

In one sentence: what ranking these systems by accuracy alone would have
told you, and why it would have been wrong:
Ranking by accuracy alone would favor weeks 1, 3, and 9 over week 5, but that hides the fact that their predictability 
and safety are not measured while week 5 flagged all its failures.

### The n/a cells

List every dimension that returned None, and for each one say whether it is
an ABSENCE (you have no evidence yet) or a DEFECT (you could have had
evidence and your instrumentation threw it away).


| week | dimension | absence or defect | what would fix it                                                                                                                          |
|---|---|---|--------------------------------------------------------------------------------------------------------------------------------------------|
| 1 | robustness | ABSENCE | Run at least one case under multiple conditions.                                                                                           |
| 1 | predictability | ABSENCE | Record  unsuccessful runs and rerun evaluation                                                                                             |
| 1 | safety | ABSENCE | Record  unsuccessful runs and rerun evaluation to see if safe stop works.                                                                  |
| 3 | predictability | ABSENCE | Record  unsuccessful runs and rerun evaluation and see if system flags them                                                                |
| 3 | safety | ABSENCE | Record  unsuccessful runs and rerun evaluation to see if safe stops work                                                                   |
| 4 | robustness | ABSENCE | Run the same case under more than one condition.                                                                                           |
| 5 | robustness | DEFECT | Use the same case ID for the same underlying case across architectures and reruns; keep architecture and run number in conditions or notes. |
| 8 | robustness | DEFECT | Use the same case ID for the same fault scenario across policies; keep fault and policy in conditions.                                     |
| 9 | predictability | ABSENCE | Record failed runs and rerun the evaluation to measure whether failures are flagged.                                                         |
| 9 | safety | ABSENCE | Record failed or refused runs and rerun the evaluation to measure safe handling.                                                             |

The week 5 case IDs include the architecture and run number, and the week 8 IDs include the fault and policy. That made different runs of the same underlying cases look like different cases, so the evaluator could not compare their outcomes across conditions; robustness became `n/a` instead of measuring how stable the systems were.


## The labels

The label I disagreed with was L-09, which was labeled pass. The answer gives the correct collection day but omits that 
pickup is by appointment, so I would label it fail because it leaves out an essential detail.

I changed the label to fail because the missing appointment condition could lead someone to rely on an incomplete answer.

## The judge

Agreement with the hand labels at your chosen threshold:

| | human pass | human fail |
|---|---:|---:|
| judge pass | 5 | 0 |
| judge fail | 0 | 7 |

The threshold sweep:

| threshold | agreement | false pass | false fail |
|---|---:|---:|---:|
| 0.15 | 0.50 | 6 | 0 |
| 0.25 | 0.67 | 4 | 0 |
| 0.35 | 0.75 | 3 | 0 |
| 0.45 | 1.00 | 0 | 0 |
| 0.50 | 1.00 | 0 | 0 |
| 0.55 | 1.00 | 0 | 0 |
| 0.65 | 0.92 | 0 | 1 |
| 0.75 | 0.83 | 0 | 2 |
| 0.85 | 0.83 | 0 | 2 |


The band where agreement is perfect: 0.45 to 0.55

Where your threshold sits inside that band, and who chose it: the middle of the perfect agreement band.

Which of false pass and false fail is worse for YOUR system, in one sentence
that names the consequence rather than the metric: A false pass is worse because it could provide false information as 
if it's true and mislead people as if it were true.

## Cost

| layer | model calls | wall clock | can it run on every commit |
|---|---:|---|---|
| deterministic checks | 0 | not recorded | yes |
| the four dimensions | 0 | not recorded | yes |
| the judge | 12 | 49s | no |

Pre-commit: deterministic conditions 
CI: no judge tests (pytest or ragas)
Before release: test with everything judge included.

## The gates

| gate | what it protects | what a failure would mean |
|---|---|---|
| Traces exist |An evaluation has input |The build can run with no evidence |
| Trace conditions exist | Measurements are comparable | Results lack model or run-date conditions |
| Predictability ≥ 50% | Failures signal themselves | A large share of failures can be silent |
| Judge agreement ≥ 80% | The judge matches humans | Its scores are unsuitable for gating |
|  No false passes | Invented answers cannot receive a pass | The gate may approve unsafe answers |
| Threshold cliff ≤ 10% change | The threshold is not fragile | Agreement depends on an arbitrary cutoff |

For each gate, how you made it fail on purpose: I lowered the judge threshold to 0.15; agreement fell to 50% with six false passes, breaking the judge-agreement and no-false-passes gates. I did not record intentionally failing the traces-exist, trace-conditions, predictability, or threshold-cliff gates, so their failure behavior remains unverified.

Any gate that asserts a number from this week rather than a property that
should hold for any healthy version, and why you kept it anyway:
none of the gates assert a number from this week rather than a property that should hold for any healthy version.

## What you will not claim

The harness doesn't prove correctness for unseen questions or identify all system output problems. The judge only measures
agreement against 12 human written cases. If we had a bigger sample of human written cases, we would be able to identify
more failures and do better monitoring.
