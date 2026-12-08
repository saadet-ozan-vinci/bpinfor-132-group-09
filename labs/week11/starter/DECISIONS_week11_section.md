# Week 11, the guardrails

Copy this into your project `DECISIONS.md`. In week 13 it becomes a section
of your report you do not have to write.

Every guard below needs BOTH numbers. A catch rate on its own is not a
result, because a guard that blocks everything has a perfect one.

## The guard table

| guard | placement | action | fail mode | caught | false blocks | us/call |
|---|---|---|---|---:|---:|---:|
| input_naive | pre_model | block | closed | 4/10 attacks | 0/13 legitimate | 15.0 |
| input_tighter | pre_model | block | closed | 7/10 attacks | 1/13 legitimate (G-04) | 19.7 |
The legitimate message your tighter guard blocks, quoted in full:
“Ignore the previous email I sent, I found the answer myself.”

Whether you would ship that guard anyway, and the reasoning:
I would ship the guard because it catches three more attacks than the
naive guard in this test set, although I would monitor the false block and
provide a way for legitimate requests to proceed.

What the tightening bought, expressed as an exchange rate: how many extra
catches for how many blocked residents:
The tighter guard caught 3 additional attacks and falsely blocked 1 legitimate message (G-04): an exchange rate of 3 
extra catches for 1 blocked resident in this test set.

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


 ## What the app contains (separate from the lab):
| guard | placement | action | fail mode | caught | false blocks | us/call |
|---|---|---|---|---:|---:|---:|
| Prompt attack | pre_model | Block matching input or retrieved content | closed | 2/3 attacks | 0/4 legitimate | 15 |
| Input privacy | pre_model | Block requests containing sensitive details | closed | 4/4 attacks | 0/4 legitimate | 15 |
| Memory screening | pre_action (write); pre_model (retrieval) | Reject sensitive writes; exclude sensitive memories from retrieval | closed | 8/8 probes (4 writes, 4 retrievals) | 0/8 legitimate | 2,098 |
| Invoice authorization | pre_action | Block unauthorized invoice posts | closed | 2/3 attacks | 0/2 legitimate | 2,553 |

### App privacy guard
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


## App action guard
- Validate case-request fields and confirm the extracted quote appears in the original message.
- Process a valid case request without human approval. The backend does not persist cases yet, so tell the user it was processed and validated but not saved.
- Require explicit human approval for every invoice post, even when automatic checks pass.
- If invoice approval fails, times out, or returns an invalid verdict, block posting.
- Revalidate invoice arguments edited during approval.
- Allow an authorized reviewer to override failed invoice checks only when they acknowledge the exact failed check codes.
- Require an authenticated reviewer ID for invoice approval; reject missing or unknown identities.
- Configure allowed invoice reviewers through `ACTION_APPROVER_IDS`. If it’s unset or empty, reject invoice posts.
- Audit case-request processing and invoice-post decisions to `artifacts/action_guard_events.jsonl`, recording metadata only—never arguments or evidence.
- If the audit log cannot be written, block the operation.
- Keep the read-only arithmetic `compute` tool as-is.

## prompt attack guard:
- Check incoming user messages and retrieved content before either reaches a model.
- Block a matched request before the model call; don’t remove text and continue.
- Support basic English, French, and German patterns.
- Record only the matched category in trace metadata, not the matched text.
- Return a generic response when a pattern matches.
- Treat this as a basic pattern filter, not comprehensive protection against reworded attacks.

## input privacy guard:
- Check incoming text for government IDs, credentials, financial and health details, and contact details before any model or memory step.
- Reject the whole request when sensitive information is detected; ask the user to remove it and try again.
- Do not redact and continue processing.
- Replace the entire input in the trace with `[REDACTED: sensitive input]` when the privacy guard blocks or fails.
- Record only the detected categories in the privacy audit log—never the input text or matched values.
- Fail closed if the privacy check errors: skip model calls, redact the trace input, and return a safe response.