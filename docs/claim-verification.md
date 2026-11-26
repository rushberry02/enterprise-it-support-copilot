# Claim-level source verification

Both internal and web RAG generation now use the same gate:

```text
Generate candidate -> validate shape/citations -> verify source support -> release answer
```

The verifier runs by default. There is no runtime bypass flag, repair loop or
automatic regeneration. Ticket tools and operational Meridian responses are not
changed; this feature applies to the two knowledge-answer generators.

## Evidence boundaries

Each structured claim is paired only with the source passages declared in its
`source_ids`. All claims are reviewed in one additional model request through the
existing provider adapter, with temperature zero and a 2,048-token output budget.
The reviewer is instructed not to borrow evidence from another claim or infer
support from document names, URLs, topic similarity or outside knowledge.

The reviewer returns one indexed verdict per claim: `supported`, `unsupported`,
or `insufficient_evidence`. All factual assertions and instructions within a claim
must be supported; partial evidence is not enough to accept the entire claim.
Supported decisions must contain nonempty verbatim evidence excerpts. Local code
checks the excerpt against the particular cited passage after whitespace
normalization. This proves the quoted text exists, not that its meaning supports
the claim; that judgment still depends on the model.

Web review uses the same first 4,000 characters per result as generation. It cannot
justify an answer using omitted text. Legacy inline cited Markdown remains
compatible, but its entire answer is reviewed as one compound claim against all
referenced passages. It is not exempt from verification. Structured output offers
more precise per-claim attribution than this compatibility path.

## Fail-closed behavior

All claims must pass. One unsupported or insufficiently supported claim rejects
the whole candidate; supported portions are not silently extracted. Bad JSON,
missing/duplicate verdicts, unknown IDs, fabricated excerpts, truncation and
provider failures also withhold the candidate. The existing clarification response
is returned with no sources and `grounded=False`; graph status becomes
`insufficient_context`. Structurally invalid candidates are rejected before any
verification model call. Rejections do not trigger web fallback or regeneration.

## Diagnostics

`generation_diagnostics.claim_verification` records acceptance, indexed verdicts,
fixed rejection codes, elapsed time, request count and available token usage.
Provider failures may record an HTTP status, never its free-form message.
Diagnostics exclude raw claims, passages and excerpts. Opt-in stage tracing adds
`claim_verification` when it executes, including provider, timing and safe error
metadata. Existing required-stage placeholders remain compatible.

Candidate and context hashes/lengths remain available in generation diagnostics.
An answer rejected by verification is never released as a successful answer.

## Evaluation

Run the root suite, including the new controlled verifier and generator tests:

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -q
```

The fixed corpus in `evals/claim_verification_cases.json` includes supported
paraphrases, multiple claims, combined evidence, incorrect numbers, invented
procedures, wrong citations, partial support, a bad claim among good ones, and
instructions embedded in a source. Expected labels are not sent to the verifier.

To compare citation-only acceptance with actual model verification, explicitly
enable live calls (consumes provider tokens):

```powershell
.venv\Scripts\python.exe -m app.evaluation.evaluate_claims --live
```

The ignored report at `evals/reports/claim-verification.json` records the provider,
model, fixture digest, correct decisions, unsupported acceptance, supported-answer
rejection, verification errors, elapsed time and tokens. Token counts are a cost
proxy; no currency estimate is made without provider pricing. This is a small,
synthetic test of fixed candidates, not a full retrieval/generation benchmark.
The frozen historical 98-case benchmark and expectations remain unchanged.

## Limits

Verification adds a serial model call, context tokens, latency and a dependency on
provider availability. The same configured model generates and verifies answers,
so correlated mistakes remain possible. It can reject useful answers or accept
misleading ones. Sources can be wrong, stale or contradictory. Source support is
not truth, completeness, security certification or a substitute for human review
of consequential actions. Measure gains and false rejections before treating this
as a quality improvement in a real deployment.

## Observed verification on 2026-11-27

- Root regression suite: **208 tests passed**. Existing formatting, filtering and
  historical routing fixtures isolate the semantic gate with explicit mocks;
  the new verifier suite and transport tests exercise the actual gate.
- Existing offline workflow scorecard: **20/20 passed**. This is controlled
  application behavior, not live-model factual accuracy.
- Live fixed-candidate comparison: **10/10 correct acceptance decisions** using
  Groq `openai/gpt-oss-20b`. Citation-only validation accepted all six unsupported
  candidates; verification accepted zero of those six. All four supported
  candidates passed; no verification errors occurred.
- Ten review calls took **11.167 seconds total**, about **1.117 seconds per
  candidate**. Reported usage was **4,188 prompt tokens and 1,806 completion
  tokens**. These short synthetic examples do not predict production latency or
  token usage for longer answers and larger evidence sets.
- Fixture SHA-256:
  `7e1f462798a268c30c9744c427fb1724ff116be761efd7b1ccb35e33b8b6a85b`.
  Local detailed reports are ignored under `evals/reports/`.

The measured improvement is specific to these fixed candidate/evidence pairs.
No new full 98-case RAG benchmark was run, and no general correctness percentage
is inferred from this small set.
