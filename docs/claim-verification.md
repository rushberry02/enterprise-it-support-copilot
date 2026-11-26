# Claim-level source verification

Both internal and web RAG generation now use the same gate:

```text
Generate candidate -> validate shape/citations -> verify support and evidence use -> release answer
```

The verifier runs by default, with no runtime bypass flag. A valid semantic
rejection permits one correction using the same evidence, followed by a fresh
verification. There is no unbounded repair loop. The source-support gate applies
to both knowledge-answer generators; operational tools have separate controls.

## Evidence boundaries

Each structured claim is paired only with the source passages declared in its
`source_ids`. All claims are reviewed in one additional model request through the
existing provider adapter, with temperature zero and a 2,048-token output budget.
The reviewer is instructed not to borrow evidence from another claim or infer
support from document names, URLs, topic similarity or outside knowledge.

Both generators also send the current question and the full set of passages
supplied to generation in a separate `quality_context`. The SAME model request
checks whether the candidate ignores useful available evidence, particularly by
answering only that information is missing. A useful partial answer can pass;
this check does not demand every related fact or an unstated yes/no policy.
The quality context cannot supply support for an uncited claim. That remains
limited to its declared passages and is validated independently.

An omission decision must identify 1-3 exact source excerpts. Local code validates
their IDs and text, then retains only the source IDs in diagnostics. Malformed
quality results fail closed. `available_evidence_omitted` permits the existing
single correction using the same evidence, followed by fresh support AND quality
checks. It does not add another routine model call or permit a third candidate.
This is a model judgment about evidence use, not a completeness guarantee.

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
provider failures also withhold the candidate. A supported corrected answer may
be released after the one correction pass. Otherwise the explanation is returned
with no answer citations and `grounded=False`; graph status becomes
`insufficient_context`. Structurally invalid candidates are rejected before any
verification model call and do not trigger correction. Provider or verifier errors
also do not trigger semantic correction. Rejections do not trigger web fallback.

Up to three exact supplied passages may be returned in a separate
`reference_passages` field. The UI labels these as source passages, not a verified
AI answer, and renders their text literally. Unsupported generated claims are
never included in these passages. The passages persist with account-scoped chat
history so users can read the available guidance without accepting rejected text.

## Diagnostics

`generation_diagnostics.claim_verification` records acceptance, indexed verdicts,
fixed rejection codes, elapsed time, request count and available token usage.
Provider failures may record an HTTP status, never its free-form message.
Diagnostics exclude raw claims, passages and excerpts. Opt-in stage tracing adds
`claim_verification` when it executes, including provider, timing and safe error
metadata. Existing required-stage placeholders remain compatible. The API records
content-free request outcomes and stage metadata keyed by request ID. Questions,
source text, credentials and raw model output are not included in these audit logs.
`revision` metadata records whether the one correction was accepted, rejected or
failed, including initial verdicts and token counts, but not candidate text.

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

## Lost-device follow-up investigation

A subsequent synthetic follow-up after an MFA question exposed topic carryover
and an invalid JSON candidate. Invalid structure is rejected before semantic
verification, even though the user sees the same source-verification fallback.
A separate earlier run recorded unsupported verdicts; its candidate text was
not retained, so its exact cause cannot be reconstructed from those verdicts.

Generation now receives the latest user request separately from conversation
background, and is instructed to preserve device-specific conditions rather than
assume the previous topic defines the device. Both generators and the verifier
request JSON-schema output for the configured, live-tested Gemini
`gemini-3.5-flash-lite` model, alongside the existing supported Groq selections.
Other provider/model combinations retain JSON-object mode. Local shape, ID,
excerpt and support checks still apply; no automatic retries, JSON repair,
unsupported-claim removal or regeneration were added.

The provider's structured-output mechanism is described in
[Google's OpenAI compatibility documentation](https://ai.google.dev/gemini-api/docs/openai#structured-output).
Schema constraints address representation, not factual correctness.

Verification on 2026-11-27: **220 root tests passed**. A focused live generation
test with two actual local passages returned four supported lost-device claims.
A subsequent full, nonpersistent knowledge-flow test of the follow-up after MFA
history returned `answered`, citing the lost-device incident procedure, with all
four claims passing verification. An intermediate full run encountered Gemini
HTTP 503 during grading; successful runs do not establish provider availability.
Tests used synthetic history with MCP disabled and changed no accounts or tickets.

## MCP planner deflection fix

A later UI response told the user to consult the knowledge base rather than
answering from it. This came from the operational MCP planner: a free-text reply
was accepted as a final answer instead of handing the request back to retrieval.
The earlier MCP-disabled checks did not cover this route.

Clear informational requests now route to retrieval in application code before
MCP starts. The tool loop also hands back free-text guidance deflections for these
requests when no write was attempted. Explicit actions, mixed advice-plus-action
requests, ticket status/history queries and live record lookups remain on the
operational path. A write result is never discarded to reroute into knowledge.
This is a conservative routing rule, not a comprehensive natural-language intent
classifier or an authorization control; backend permissions remain independent.

Validation on 2026-11-27: **224 root tests passed**, including an API/graph
regression with MCP enabled and controlled retrieval/generation. A live
MCP-enabled graph test with synthetic MFA history and the lost-device follow-up
returned `answered`, `meridian_handled=False`, no operational tool calls, a cited
incident procedure and four supported claims. It changed no accounts or tickets.

## Current reliability workflow

The broad reliability work supersedes the earlier phrase-matching shortcut:
operational routing now uses structured handoff, clarification, limitation and
result-summary tools for arbitrary question wording. See
[pipeline reliability](pipeline-reliability.md) for the current behavior,
evaluation procedure, request budgets and remaining limitations.
