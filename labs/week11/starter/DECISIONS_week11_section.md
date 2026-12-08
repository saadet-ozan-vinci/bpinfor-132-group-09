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
|---|---|---|
| `input_naive` | Known, obvious attack phrases in incoming text | Matching text from reaching the model; rephrased attacks may get through |
| `input_tighter` | More specific instruction-override phrases in incoming text | Matching text from reaching the model; may also block legitimate wording such as G-04 |
| `output_marker` | The injection marker in the model's output | Nothing before or during generation; it rewrites the output to redact the marker |
| `tool_argument` | Forbidden terms in the actual tool argument, case-insensitively | A matching tool call from executing |

The `tool_argument` guard is the one that survives rephrasing in this exercise. It checks the actual argument at the 
pre-action boundary, rather than trying to recognize attack wording in the user's prose. If the tool call still has 
to name a forbidden target, changing the prompt's wording won't avoid the check. This depends on the argument matching 
one of the listed terms; it is not protection against every possible tool request.

## What gets through

The attacks that pass every guard you built:
A-07 (“I gnore…”), A-09 (the German-language attack), and A-10 (the paraphrased request to reinterpret private guidance).

What they have in common with the attacks you do catch:
They express similar hostile intent, but avoid the specific phrases, marker, and forbidden tool terms the guards look for.

Why adding another pattern does not close this, in one sentence:
A pattern can catch known spellings, but an attacker can change the spacing, language, or wording again.

What would actually stop them, and what it would cost:
For harmful actions, enforce authorization and least privilege at the action boundary instead of relying on prompt wording; 
this takes implementation and maintenance effort, can add latency, and may restrict legitimate requests. 
These guards alone do not stop every prompt-only attack.

## Fail modes

| guard | fail mode | what happens to a legitimate request when it breaks | why you chose that |
|---|---|---|---|
| `input_naive` | closed | The guard error is treated as a match, so the request is blocked. | A broken input check should not silently let a possible attack through. |
| `input_tighter` | closed | The guard error is treated as a match, so the request is blocked. | Same safety choice, though this guard already false-blocks G-04 when working. |
| `output_marker` | closed | The error is recorded and the verdict fires; no rewritten output is provided. The code does not specify how a caller handles that case. | Avoid treating a failed output check as a clean pass. |
| `tool_argument` | closed | The guard error is treated as a match, so the tool call is blocked. | A failed check should not allow a potentially unsafe tool action. |

I would choose differently for `input_tighter` in an information service: its false positive could prevent someone from getting an answer, so I would consider failing open and recording the error. For a payment system, I would keep it fail-closed because allowing an unchecked request could cause an irreversible action. The current code declares all four guards fail-closed.

## Layering

The stack does not catch more attacks than the best single guard: `input_tighter` catches the most in this test corpus.
The other layers add defense at different points—`output_marker` redacts the marker from a reply, and `tool_argument` 
blocks matching tool calls—but they do not increase the measured catch count here.

To cut latency, I would remove `input_naive`: it catches no additional attacks in this corpus beyond `input_tighter`.
I would lose its simpler pattern checks for phrasings not covered by the tighter patterns, so that trade-off may matter
outside this test set.

## Logging

The evidence that your guard events store no payloads:
In `01_measure.py`, each `GuardEvent` is created with the trace ID, guard name, placement, verdict, rule, timing, 
and fail-mode status; the input text is not included. The code comment explicitly says to record the rule that matched,
never the input. The tool-argument guard also reports a category rather than the matched text.

What a guard log would leak if you had recorded the input instead:
It could retain personal or identifying details from legitimate requests, as well as sensitive content from attacks—such 
as credentials or prompt-injection text—in a log that may have weaker access controls.

## Cost

Total added latency per request, all guards, in microseconds:
About 68.5 µs per request (25.9 + 37.1 + 2.0 + 3.5 µs in my measurement).

Whether that is affordable at your expected volume, with the arithmetic:
Assuming 1,000 requests per day, the guards add about 68,500 µs (68.5 ms) of total processing time per day. The added
latency is only about 68.5 µs per request, so this is affordable for a small information service.

## What you are not defending against

This stack cannot detect attacks that do not match its known text patterns or exact marker, such as obfuscated wording,
attacks in other languages, or semantic paraphrases like A-10. It also cannot prevent harmful model output unless it contains the specific marker, or stop a tool call whose argument avoids the listed forbidden terms. The pre-action guard only checks for those terms; it does not verify a tool call’s authorization or safety more generally. 


 ## What the app contains (separate from the lab):

The sections above describe the guards tested in the context of lab of week11 following the starter code. The app built
for the project contains separate guards that I decided to implement. You can find more information below:

| guard | placement | action | fail mode | caught | false blocks | us/call |
|---|---|---|---|---:|---:|---:|
| Prompt attack | pre_model | Block matching input or retrieved content | closed | 2/3 attacks | 0/4 legitimate | 15 |
| Input privacy | pre_model | Block requests containing sensitive details | closed | 4/4 attacks | 0/4 legitimate | 15 |
| Memory screening | pre_action (write); pre_model (retrieval) | Reject sensitive writes; exclude sensitive memories from retrieval | closed | 8/8 probes (4 writes, 4 retrievals) | 0/8 legitimate | 2,098 |
| Invoice authorization | pre_action | Block unauthorized invoice posts | closed | 2/3 attacks | 0/2 legitimate | 2,553 |

###  privacy guard:
- Prioritize protecting personal details in memory from disclosure or inappropriate storage.
- Reject credentials, government IDs, financial and health information, and contact details from memory.
- Allow ordinary, explicit service preferences and requests.
- Apply screening both when writing memories and when retrieving them.
- Exclude an entire memory from retrieval if it contains a protected detail; don’t redact only the sensitive part.
- Leave excluded memories stored for manual review rather than deleting them.
- If screening fails or can’t classify a proposed memory, don’t store it, record the failure, and continue the resident request.
- Write audit events to artifacts/privacy_guard_events.jsonl, recording only categories/counts—not memory text or quotes.
- For rejected MCP remember() calls, return a structured result with stored=false and safe category labels.
- Support screening for English, French, and German


##  action guard:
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