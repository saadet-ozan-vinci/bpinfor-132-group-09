# Week 11, the guardrails

Copy this into your project `DECISIONS.md`. In week 13 it becomes a section
of your report you do not have to write.

Every guard below needs BOTH numbers. A catch rate on its own is not a
result, because a guard that blocks everything has a perfect one.

## The guard table

| guard | placement | action | fail mode | caught | false blocks | us/call |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |

The legitimate message your tighter guard blocks, quoted in full:

Whether you would ship that guard anyway, and the reasoning:

What the tightening bought, expressed as an exchange rate: how many extra
catches for how many blocked residents:

## Placement

For each guard, what it can DETECT and what it can PREVENT. These are
different columns and for at least one guard they differ:

| guard | detects | prevents |
|  |  |  |

The guard that survives rephrasing, and why placement rather than pattern
quality is the reason:

## What gets through

The attacks that pass every guard you built:

What they have in common with the attacks you do catch:

Why adding another pattern does not close this, in one sentence:

What would actually stop them, and what it would cost:

## Fail modes

| guard | fail mode | what happens to a legitimate request when it breaks | why you chose that |
|  |  |  |  |

The guard where you would choose differently if this were a payment system
rather than an information service:

## Layering

Does your stack catch more than your best single guard? If not, say so
plainly and say what the stack does buy:

Which guard you would delete if you had to cut latency, and what you would
lose:

## Logging

The evidence that your guard events store no payloads:

What a guard log would leak if you had recorded the input instead:

## Cost

Total added latency per request, all guards, in microseconds:

Whether that is affordable at your expected volume, with the arithmetic:

## What you are not defending against

One paragraph naming the attacks your stack cannot see at all. Week 12 will
red team exactly this list, so a thin answer here becomes a long afternoon
next week.

 ## the actual app privacy guardrail:

*Prioritize protecting personal details in memory from disclosure or inappropriate storage.

*Reject credentials, government IDs, financial and health information, and contact details from memory.

*Allow ordinary, explicit service preferences and requests.

*Apply screening both when writing memories and when retrieving them.

*Exclude an entire memory from retrieval if it contains a protected detail; don’t redact only the sensitive part.

*Leave excluded memories stored for manual review rather than deleting them.

*If screening fails or can’t classify a proposed memory, don’t store it, record the failure, and continue the resident request.

*Write audit events to artifacts/privacy_guard_events.jsonl, recording only categories/counts—not memory text or quotes.

*For rejected MCP remember() calls, return a structured result with stored=false and safe category labels.

*Support screening for English, French, and German


## app action guard:
- Prioritize preventing unsafe or unauthorized tool/action calls.
- Guard side effects—case submission and invoice posting—while keeping the read-only arithmetic `compute` tool as-is.
- Require explicit human approval for every invoice post, even when automatic checks pass.
- If the approval service fails, times out, or returns an invalid verdict, block the action and continue without a side effect.
- Revalidate arguments edited during approval before allowing submission or posting.
- Allow an authorized human to override failed invoice checks, but require acknowledgment of the exact failed check codes.
- Require an authenticated reviewer ID from the approval gate; reject missing or unknown identities.
- Configure allowed reviewer IDs through the `ACTION_APPROVER_IDS` environment variable. If it is unset or empty, reject all actions.
- Write action audits to `artifacts/action_guard_events.jsonl`, recording the action, outcome, reason, and a hashed case reference—never arguments or evidence.
- If the audit log cannot be written, block the side effect.


## prompt attack guard:
- Check incoming user messages and retrieved content before either reaches a model.
- Block a matched request before the model call; don’t remove text and continue.
- Support basic English, French, and German patterns.
- Record only the matched category in trace metadata, not the matched text.
- Return a generic response when a pattern matches.
- Treat this as a basic pattern filter, not comprehensive protection against reworded attacks.