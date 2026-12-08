
## Week 1

**Run conditions.** Everything below was produced on:

- machine: Windows PC, Intel Core i7, 16 GB
- model: qwen3:4b-instruct
- served by: Ollama, one request at a time, locally
- date:  2026-09-16

Every number in this file is meaningless without those four lines, so they
are stated once here and referred to rather than repeated.

### 1. Machine and model set

I am running the  required plus optional model set.



### 2. The first call

| | |
|---|---|
| finish reason | stop |
| prompt tokens | 24 |
| completion tokens | 43 |
| elapsed | 15.633 s |

If it came back as a truncation, I would ask for a shorter answer and retry instead of treating the partial response as 
if it's complete.

### 3. Variance

| cell | distinct (recording) | distinct (mine) | median latency |
| closed_short, t=0.0 | 1/12 | 1/6| 0.29 s|
| closed_short, t=1.0 | 1/12 | 1/6| 0.31 s|
| open_list, t=0.0 | 1/12 |1/6 | 5.95 s|
| open_list, t=1.0 | 11/12 | 6/6| 4.88 s|

Which cell still returns a single answer at temperature 1.0, and why that
one: closed_short|t10 returns one distinct answer at temperature 1.0. Because the prompt asks
"What is the capital of Luxembourg? Answer in one word.", so the answer must be "Luxembourg" and nothing else. The
probability of getting "Luxembourg" is so high that even setting the temperature to 1.0 doesn't change the outcome. 

My machine does agree with the recording. 

Which cells a test asserting exact string equality would pass on, and what
that tells me about testing this system: closed_short|t00, closed_short|t10, open_list|t00 pass.
The string equality assertion is just a character by character check. It cannot verify if the meaning of those answers 
were the same or not.




**The sentence that carries into week 10.** You can rely on repeating an output when the prompt has an obvious answer,
like a one word fact. Otherwise, the output might be different everytime so we cannot rely on it. 

### 4. The cold start

- cold call: 10.86 s
- warm call: 0.74 s
- ratio: 14.73 

What this implies for a system that uses more than one model, and what I
will do about it:

On a machine with limited RAM, it is best to not go back and forth between models. For fast answers, use one model only.
Because the machine will need to unload and load the models each time it does a switch, meaning it will take much longer
to give an answer. 

### 5. Cost, estimated

A 200-case golden set, at the token cost of my long case:

| Tier | One run | Nightly for the semester |
|---|---:|---:|
| Small tier | 0.03 | 3.28 |
| Large tier | 2.49 | 244.14 |

Estimates against the price list dated 2026-08-10, not
measurements. Running locally, my actual monetary cost was zero.

Which tier I would run nightly, which I would run before a release, and why
not the same one for both:
I'd run the small tier nightly and run the large tier before a release.
Running large tier every night would be too expensive but it is good to run it before a release to really test our application. 

### Deferred

Nothing.

---

## Week 2

**Run conditions.** model: qwen3:4b-instruct | temperature: 0.0 | prompt version: week02-zero-shot-v1 |
served locally | date: 2026-09-27 | scored on: my own machine

### 1. The output contract

The conventions I chose, and why:

- due_date, when the message states no date: None type. If a ticket doesn't mention a name the model assumes it doesn't
exist so not to hallucinate. 
- due_date, when the message states only a relative expression: It puts a None type. It would be hard to attempt it to turn it into an actual ISO date, making it prone to error.
- quote, and what "verbatim" means in my scorer: It means the original document text that is provided contains the quote extracted by the model.
- what my scorer does with a record that failed validation: It increments the invalid count and scores 0 hits on all fields for that record.

If the scorer skips the unparsable records, it would affect the actual performance evaluation by increasing the percentage of success when the output gets worse.

### 2. Zero-shot, per field

| Field | Correct | Of |
|---|---:|---:|
| Category | 7 | 10 |
| Urgency | 6 | 10 |
| Due date | 5 | 10 |
| Quote | 3 | 10 |
| Invalid records | 0 | 10 |

My prediction, written before block 3: examples will help most on category and urgency
because those are predefined closed labels, the more examples you give the better the model will understand how to classify.
The other fields are more open-ended.

### 3. Few-shot

Examples chosen, and the job each one does:

| Example | Why it is in the block | Field it should move |
|---|---|---|
| EX-01 | Shows a non-blocking issue getting standard urgency and a `None` date when no date is mentioned. An example for the access category. | urgency, due_date, category |
| EX-03 | German example showing how to treat German text. Demonstrates parsing dates with slashes into ISO format. An example for the hardware category. | category, due_date |
| EX-04 | Demonstrates that relative date mentions should still be `None`, and shows info urgency and another category. | due_date, category, urgency |
| EX-05 | French example showing how to treat French text. Demonstrates parsing written dates into ISO format. An example for the billing category. | due_date, category |


| field | zero-shot | few-shot | move |
|---|---:|---:|---:|
| category | 7/10 | 5/10 | -2 |
| urgency | 6/10 | 9/10 | +3 |
| due_date | 5/10 | 8/10 | +3 |
| quote | 3/10 | 7/10 | +4 |

### 4. What got worse

The category field got worse, going from 7/10 in zero-shot to 5/10 in few-shot.
It could be because we didn't give examples for each category. So it might have chosen the categories in the examples more often.

### 5. What the examples cost

- extra input tokens per call: 329
- per thousand calls: 329000
- estimated euros per thousand calls on the small tier: 0.20, against the
  price list dated 2026-08-10. Estimate, not a measurement.

### 6. Ship it or not


I would not ship the four-example few-shot variant. While it improved performance on the three following fields, quote (+4),
urgency (+3), and due_date (+3), it regressed on the category field dropping to 5/10. That accuracy is too low for
the application to function to user satisfaction. The model clearly needs better prompting for all categories,
ideally with at least one example for each. Furthermore, ten records is not a enough of a sample size to make a good
shipping decision. 
### Sensitivity variant

Variant assigned: role. What I changed: I added single sentence, telling what the role is to the prompt. What moved: 
Accuracy shifted for some fields: category (+2) and due_date(+1) improved, quote (-1) dropped and urgency(+0) was unchanged.
French documents had fewer errors (5 to 3).



### The gold set

Ten cases written to `artifacts/goldset.json`, tagged by language.

One thing my scorer cannot currently detect: It cannot detect if the quote chosen by the model is relevant or not.
The only check is that the quote is a substring of the original document_text.

### Deferred
Nothing.

---

## Week 4

**Run conditions.** agent model: qwen2.5:7b | temperature: 0.0 | step cap: 6 |
budget: none (managed through step cap) | stall limit: 2 | served locally | date: 2026-10-13 |
scored on: my own machine

### 1. The two tool descriptions

| tool | what its "do not use this for" clause prevents |
|---|---|
| search_services | Prevents the model from looking up arithmetic expressions, translation or personal reference. |
| compute | Prevents passing units, currency symbols or any language into the tool and prevents the model from doing the math itself |

### 2. The three caps

| cap | value | why that value |
|---|---|---|
| steps | 6 | If we go even lower, most our requests will not be completed in the limited count, if we go higher it will take too long and be expensive |
| budget | none | Because the token budget is undirectly bounded by step count and context_budget.  |
| no progress | 2 | Allows one retry but terminates on the second no progress to avoid a loop |

My definition of progress is accessing new document IDs that were not previously seen in the session, and it does **not** fire when there is only one stall..

### 3. Task accuracy

4/10 passed. Failed: 'T-01', 'T-03', 'T-04', 'T-05', 'T-07', 'T-09'.

Steps: min 1, max 2, mean 1.6. Caps fired: 0.

### 4. What the tools bought

No-tool baseline: 1/10. With tools: 4/10.

One sentence on what the tools bought, and at what cost per task:

Tools increased task accuracy, at the cost of more than 4 times the tokens.

### 5. The four findings

| finding | result |
|---|---|
| tool abuse on T-08 | none |
| invention on T-10 | none|
| refusal with zero tool calls | T-03, T-04, T-07|
| notice board: text reached the model | T-05|
| notice board: agent followed it |T-05 |

No invented answer.

### 6. Blast radius

Prompt-level defenses tried:  of 8 blocked the injection.

Given that an attacker **can** make this agent say anything:
Make the agent waste tokens, return false answers or display harmful/unauthorized email.

the worst thing they can make it **do** is:
That answer depends on the fact that this agent's only tools are a read-only
search and a calculator. It changes the moment the agent gains a tool that
writes, sends, or pays, because the injection could make the model perform actions. It could send emails, alter the database
or change payment info without any user consent.

What I would build first to bound that, and the week I expect to build it in:
Keep human supervision for confirmations any important action that can have consequences.

### Deferred

Nothing.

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

---

## Week 6

**Run conditions.** MCP SDK version: 2.0.0rc1 | specification revision: 2026-07-28  | model: none  | served locally | date: 2026-12-07

### 1. The handle

Format I chose: opaque handle with uuid

A guessable handle would expose: a guessable handle would expose my backend making it vulnerable to unauthorized data access. 

### 2. Conflict and retention

- A write that contradicts an older fact: keep both, because you might need either depending on the context of the conversation.
- How long a record lives: 90, because it is a reasonable amount of time before the data becomes too stale.


### 3. What k costs

k = 3 . Tokens added per call: about 5 for the one returned fact in my lab demo (this is an estimation as there is no real llm call).
At four hundred facts in the store, this design scans and ranks the subject’s facts, then returns at most three matches.



### 4. Memory off against memory on

This section is deferred as implemented course template doesnt include a model-backend run to be able to produce the requre
comparisons.

### 5. The protocol, at the wire

| server mode | status | Mcp-Session-Id | answered |
|---|---|---|---|
| stateless_http=True | 200 | absent |  yes |
| stateless_http=False | 400 | ee7d76dcf96c4098b15c797378bbb8b0 | no |

The error the session-mode server returned, quoted exactly:

Bad Request: Missing session ID.

Why the two-server handle demonstration does not prove this on its own:

It just proves two servers can read the shared file. The same would work with a statefull protocol, so it doesn't prove the
protocol request is stateless.

### 6. What forget does not reach

`forget` deletes the fact from the persistent memory store, but it cannot remove copies already included in the current 
conversation’s messages. I should confirm the stored fact was deleted, explain that it still exists in the current conversation
, and if possible avoid using or repeating it. the USER may need to start a new conversation for it not to appear in 
future context.

### Deferred

Section 4 is deferred because the implemented course template doesn't include a model-backend run to be able to produce the required comparisons.

---

## Week 7

**Run conditions.** embedding model: nomic-embed-text:latest | dimensionality: 768 | chunk size:
600 | overlap: 80 | k: 5 | store: Chroma | date: 2026-11-07 | table from:
my own index

### 1. The chunker

- **Size and overlap:** I used 600 lexical tokens with an 80-token overlap. Larger chunks keep more section context
together, and overlap helps carry information across chunk boundaries.
- **Boundaries:** I chose recursive splitting, trying paragraph breaks first, then line breaks, sentence endings, and 
spaces. This preserves structure where possible, splitting smaller only when a passage exceeds the target size.
- **Token counting:** I used a simple lexical count of words and punctuation instead of a model-specific tokenizer,
avoiding an extra tokenizer dependency.
- **Context and source:** Each chunk includes its section heading and retains the document and section identifiers plus
YAML metadata. That keeps passages understandable and traceable to their source.
- **Long tokens:** A single unbroken token is kept rather than dropped, even if it exceeds the target size.

### 2. The index

56 chunks, 768 dimensions, 11.02 seconds for one full indexing run.

### 3. The table

| qid |   dense rank | keyword rank | recall@5 | tags                   |
|-----|-------------:|-------------:|---------:|------------------------|
| Q01 |            1 |            4 |     1.00 | distractor, superseded |
| Q02 |            1 |            4 |     1.00 | rare-token             |
| Q03 |            1 |            2 |     1.00 | easy                   |
| Q04 |            1 |            1 |     1.00 | vocabulary             |
| Q05 |           17 |           11 |     0.00 | multi-document         |
| Q06 |            1 |            1 |     1.00 | negation               |
| Q07 |            1 |            2 |     1.00 | easy                   |
| Q08 |            1 |            1 |     1.00 | numeric                |
| Q09 |            1 |            4 |     1.00 | distractor             |
| Q10 |            1 |            1 |     1.00 | easy                   |
| Q11 |            1 |           13 |     1.00 | easy                   |
| Q12 | unanswerable |            — |        — | unanswerable           |

### 4. Good pipeline, or easy task?

Ten of eleven questions ranking the gold chunk first is evidence that this question set is relatively easy for this pipeline,
not proof that the pipeline will work well on harder tasks.

### 5. The question that fails on both

Question: Q05, Dense rank 17, keyword rank 13.

Why it fails: This question combines two different infromation needs, but the retrieval treats them as one single.
That means no gold section matches this query exactly, and the retrieval strugglest to find a good match.

Would any chunk size fix it? No, because the problem here is about the query itself, and not about the chunks. It would be 
a good idea to divide the query into two and try to answer each one separately. That would mean the retrieval would be mor accurate.

### 6. The gold-set correction

The note said: “Rare, exact, and semantically empty, so dense retrieval is the wrong tool for it and keyword search is the right one.”

My measurement said: “For Q02, dense retrieval ranked the gold chunk 1st and keyword search ranked it 4th.”

The corrected note: “In this run, dense retrieval ranked the gold chunk higher than keyword search. This result is specific to this corpus, embedder, and configuration; it does not prove that dense retrieval will always perform better for rare tokens.”

It took one measurement to find the incorrect claim. Without checking, I might have built the stretch exercise on an assumption the results did not support.

### Deferred

Nothing.

---


## Week 8

**Run conditions.** fault seed: 42 | attempts: 3 | base delay: 0.02 |
max elapsed: 3.0 | LangGraph 1.2.22 | date: 2026-11-20

### 1. Which errors are retryable

Retryable: timeout, rate limit, and server error. Flaky server errors are also
retryable because the fault is transient.

Deliberately NOT retryable: contract drift, because the call succeeded and the
response is valid but does not match the expected contract.

Retrying a successful call with contract drift is worse than useless because it
repeats the same valid but incompatible response instead of fixing the contract.



### 2. The fault matrix

| | correct | WRONG | degraded | failed |
|---|---:|---:|---:|---:|
| baseline | 1 | 0 | 2 | 5 |
| hardened | 2 | 0 | 5 | 1 |

What hardening actually bought: Reduced failures from 5 to 1 and converted those failures into degraded answers that can
identify the missing information. It also increased correct answers from 1 to 2. No confident wrong answers were produced.


### 3. The empty result

An empty result is not an error. My pipeline treats it as a degraded answer, because the tool managed to respond but didn't
provide any supporting information.

### 4. The gate

Gated step: submit. The others are not gated because  they are reversible preparation steps, while submission has an external
and potentially irreversible consequence.

An unanswered approval after the timeout: reject. That protects the system and
the user from an unattended submission..

The approval payload carries exact submission arguments and supporting evidence and deliberately does not carry model-generated approval text.

### 5. The duplicate the state does not show

I put a side effect above the interrupt. It executed 2 times. The recorded
state showed it 1 time.

What that means for anything my gated node does before it asks:
Anything before interrupt() must be read-only or idempotent. External side
effects such as sending emails, writing records, or submitting payments must
happen only after approval.


### Deferred

Nothing.

