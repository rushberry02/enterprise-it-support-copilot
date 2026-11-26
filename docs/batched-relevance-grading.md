# Batched relevance grading

Initial relevance checks and second reviews use batches of at most five nonempty
chunks. Each response must contain an explicit decision for every supplied
`chunk_index`. Original list positions are used rather than model-assigned IDs;
reordered responses are accepted, while missing, duplicate, unknown or incorrectly
typed indices reject the entire operation.

The current response uses `contribution`: `direct_answer`, `partial_evidence`,
or `none`. Both direct and partial contributions produce `relevant=True` in the
application result. Missing an exact policy decision must not eliminate a useful
fact, condition, alternative or safety instruction. The second review now has an
independent fact-finding prompt rather than repeating the initial prompt; rescued
evidence still requires an exact excerpt from that same chunk.

## Execution

1. Reject blank chunks locally without calling a model.
2. Grade nonempty chunks in batches of five.
3. Collect initial negatives and regroup only those into review batches of five.
4. Perform fresh reviews without supplying initial grades, reasons or accepted
   chunks. A recovered chunk requires a verbatim excerpt from that same chunk.
5. Preserve original chunk objects, metadata and retrieval order. Only final
   positives reach answer generation. Provider or malformed-batch failures
   propagate. An invalid rescue excerpt leaves that initially rejected chunk
   rejected, without discarding independently accepted evidence from other chunks.

The model sees multiple chunks in a request and is instructed to judge each one
on its own evidence. This retains individual decisions, but does not provide the
input isolation of the previous one-chunk-per-call implementation. Exact excerpt
matching prevents recovery using another chunk's quote; it does not guarantee
the semantic relevance decision is correct.

## Request budget

For N nonempty chunks and R initial negatives, grading requires:

```text
ceil(N / 5) initial calls + ceil(R / 5) review calls
```

Fifteen initially accepted chunks require three grading calls. Fifteen initial
negatives require at most six grading calls including review, versus thirty in
the previous implementation. Generation, verification and operational routing
remain separate. Fewer requests and repeated prompts reduce overhead, but large
inputs and account token/daily quotas can still produce HTTP 429.

Single-item batches retain an 800-token response budget; larger batches allow
2,400 tokens for individual reasons and review excerpts. Truncated output fails
closed. There is no silent fallback to whole-set acceptance. The shared provider
adapter now allows one same-request retry for HTTP 502/503/504, never quota errors;
see the broader [reliability workflow](pipeline-reliability.md).

## Diagnostics and validation

`grading_result.grading_diagnostics` reports batch size, initial request count,
and review request count. Evaluation reports include these counts alongside
existing per-chunk flags; source excerpts are not retained in grading results.
Stage tracing continues to capture actual provider request counts and timing.

Tests cover maximum batch sizes, sparse and final partial batches, original index
mapping, reordered replies, blank chunks, wrong types, duplicate/missing indices,
cross-chunk excerpt rejection, later-batch failures, filtering and graph routing.
Historical knowledge expectations remain unchanged. A fresh live run is needed
to assess model relevance quality; request-count reductions are not an accuracy
claim.

## Verification on 2026-11-27

- Root suite: **219 tests passed**, including seven new batch-boundary and
  validation tests. Existing routing, diagnostic and filtering fixtures now use
  the explicit batch response contract.
- A live MFA recovery knowledge-flow check with Gemini `gemini-3.5-flash-lite`
  completed with status `answered`. Grading took three initial and three review
  requests. Five retained passages reached generation, and all three generated
  claims passed the source-support verifier.
- The live check included Unicode conversation history under strict Windows
  cp1252 output to exercise the earlier logging failure. It used a temporary,
  nonpersistent graph with MCP disabled and made no ticket/account changes.
- This is a targeted successful run, not a new full 98-case benchmark or a
  guarantee that future requests cannot encounter provider limits.
