# Week 7: a RAG pipeline you can score

Copy this into your `DECISIONS.md` and fill it in.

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
