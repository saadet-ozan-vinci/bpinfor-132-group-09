# Week 6: memory, a stateless MCP server, and an A2A channel

Copy this into your `DECISIONS.md` and fill it in.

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
