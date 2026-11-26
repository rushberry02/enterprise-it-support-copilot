# Question-to-answer reliability

This work addresses shared workflow failures rather than adding exceptions for
individual questions. The original historical 98-case benchmark is preserved;
the breadth checks here are a separate, synthetic development evaluation.

## Structured operational routing

The MCP planner must select a tool on every turn. Client-side tools provide four
explicit outcomes: `knowledge_base_lookup`, `ask_followup`,
`operation_unavailable`, and `summarize_operations`. Knowledge handoffs enter
retrieval without answering from planner memory. Operational clarification is
separate from a final record result. Summaries require actual tool observations;
free-text claims of success or instructions to consult the KB are not final
answers. A handoff after a write preserves its actual result and never repeats
the write. Backend identity, ownership, field validation and admin confirmation
remain enforced independently.

There is no question-phrase allowlist for deciding whether to search the KB.
Business guards for credential disclosure and employee activation remain separate.
Structured routing can still be misclassified by a model, so the live suite checks
that informational questions cause no operational calls.

## Focused retrieval and state

Each allowed new turn clears transient evidence, outcomes and pending proposals
while preserving conversation messages. Retrieval searches the latest question
first, with one bounded history query when prior context exists. The two generic
policy/troubleshooting searches were removed. History is limited to four messages
of 500 characters each and is marked as background. Generation and grading receive
the latest question explicitly so topic changes are not replaced by older topics.

At five hits per query, a standalone question retrieves at most five unique chunks;
a question with history retrieves at most ten. Batched grading takes one or two
initial requests and up to one or two review requests respectively. The grader
retains partial evidence and uses per-chunk IDs. Invalid second-review excerpts
cannot rescue a chunk or discard other initially accepted chunks.

The MFA alternate-method follow-up exposed remaining exact-answer bias. Grading
now labels direct answers and useful partial evidence separately; both are kept.
Second review uses a distinct fact-finding prompt. Generation states useful known
facts before narrowly scoped gaps and does not infer a policy exception from
silence. The verifier's existing request now also checks evidence use against the
current question and all passages supplied to generation. A validated omission
can trigger the same single correction; the entire corrected answer must pass
both support and evidence-use checks. See the [verification details](claim-verification.md).

Web results are also graded individually and filtered before generation. A
relevant result no longer causes the full web result set to be accepted.

## Output, correction and readable evidence

Supported provider/model combinations request JSON Schema output for grading,
classification, generation and verification. Local validators still reject missing
or duplicate decisions, invalid IDs, incomplete output and fabricated excerpts.
Model-output exceptions have fixed validation codes without raw source/model text.

A complete candidate rejected for semantic support can be corrected once using
the same passages. The revised whole answer must pass citation and source-support
validation again. There is no third attempt, automatic source reassignment, or
return of selected claims from a rejected candidate. Format, verifier and provider
errors do not trigger semantic revision.

When no verified candidate is released, users can open a separate panel containing
up to three exact supplied passages. These are explicitly not a verified AI answer.
Only cited sources appear in accepted-answer source lists, with original numeric
IDs preserved. Section metadata now labels continuation text by its starting
section rather than the next heading inside a chunk.

## Availability and observability

The provider adapter retries an identical model request once for HTTP 502/503/504
after 0.5 seconds. It does not retry quota, authentication or transport errors.
This is not a retry of an MCP/business operation. Tests verify that a summary-model
retry after ticket creation does not create another ticket. The readiness probe
retains a zero-retry, one-request contract.

API responses distinguish model contract errors, provider limits and availability
failures. Request IDs and content-free stage outcomes are logged for diagnosis;
questions, source text, identities, secrets and raw candidates are omitted. A
failed check is not reported as a successful answer or a missing policy.

Typical standalone knowledge turns require four or five model requests with MCP
enabled; historical-context turns can need up to seven. A semantic correction adds
two more requests. Transient HTTP retries add at most one attempt to an affected
model call. Token/account quotas and concurrent usage can still produce HTTP 429.

## Reproducible checks

Offline regression tests cover routing, operations and role isolation, context,
state reset, batch boundaries, JSON contracts, excerpt matching, corrections,
literal source display, citation IDs and privacy of audit logs:

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -q
```

`evals/reliability_cases.json` contains 25 fixed scenarios covering all 20 local
documents, MFA and device-loss follow-ups, absent company policy, out-of-scope
requests, and secret refusal. The live runner uses real Pinecone/model calls and
MCP tool discovery. It replaces tool execution with a blocking session, so no
employee/device/ticket read or write can execute. Any attempted operational call
fails the informational case. This is not a live business-workflow test.

```powershell
.venv\Scripts\python.exe -m app.evaluation.run_reliability --live --delay 30 --output evals/reports/reliability-fresh.json
```

The runner requires a fresh output path, saves after every case, records code and
fixture digests, and stops on quota errors without automatic evaluation retries.
Reports exclude candidate/source text. They include routing status, actual cited
documents, simple content checks, verifier decisions, revisions, stage timing,
request counts and token usage. `--ids` selects targeted cases without changing
expectations. Provider token and embedding usage can incur charges.

## Validation on 2026-11-27

The offline regression suite passed 248 tests. The offline scorecard passed all
20 checks. A complete live run using `gemini-3.5-flash-lite` passed 24 of the 25
fixed knowledge scenarios (`evals/reports/reliability-20261127-v2.json`). Its app
source digest was `42fad95cc542b06dd895d4924b8ac5ec8697a344d35ef6c87d09a57bd36ab6b9`.
All informational scenarios avoided operational calls. MFA recovery, device loss,
topic-changing and referential follow-ups, absent policy, out-of-scope requests
and credential refusal passed. The device-loss candidate required one correction;
the corrected whole answer passed verification.

The remaining `rel-016` offboarding case returned an answer with the expected
document and accepted claim verification, but missed the literal word `access`.
It remains a failed check in the frozen report; support verification alone does
not establish completeness. The report intentionally stores no candidate text,
so that original wording cannot be retrospectively assessed.

A separate targeted run was manually inspected without changing the fixture
(`evals/reports/reliability-offboarding-review-20261127.json`). It correctly
explained that disabling an account does not prove external sessions were revoked
and must not be described as complete automated offboarding. It cited the expected
passage and passed claim verification. That fresh answer also omitted `access`,
so its literal-word check failed despite answering the question. This identifies
a limitation of that lexical check; it does not retroactively pass the original
unrecorded candidate or establish correctness across other phrasings.

The live run consumed 169,438 prompt tokens and 21,778 completion tokens,
excluding development runs, embedding usage and later targeted checks. An earlier
partial development run is preserved separately and is not a full baseline.
The historical 98-case benchmark was not rerun or replaced.

Those breadth results predate the later alternate-MFA-method evidence-use change.
The reported source digest identifies that tested version; they are not a fresh
25-case evaluation of the extension.

### Alternate-method follow-up

The follow-up question about a lost phone with another registered MFA method
exposed false negatives in grading and unhelpful missing-information answers.
The source FAQ says registering two methods prevents one lost device causing
lockout. Section 5.2 describes TAP recovery without a registered method, but does
not explicitly state a TAP requirement or exemption when another method works.
No policy text was changed to invent that decision.

The repair adds the three-way grading contract and independent second-review
prompt described above. The existing verifier request now also checks whether
the candidate ignores available evidence about conditions or alternatives in the
current question. Only a locally validated omission can trigger the existing
single correction. More passage context increases verification input tokens;
the number of routine model requests is unchanged.

Five controlled regression tests cover omission-triggered correction, the second
candidate's independent check, no third attempt, malformed quality output,
fabricated omission excerpts, content-free diagnostics, and the rule that uncited
quality context cannot support a claim. The root suite passed 253 tests after
adding these checks. As with the original claim verifier, model-based quality
review can still miss omissions or reject useful answers.

The final focused live run (`evals/reports/partial-evidence-20261127-v3.json`)
returned verified partial answers for all four manually inspected questions:
alternate-method MFA, no-usable-method recovery, working FIDO2 after phone loss,
and offboarding/mailbox retention. This is not a four-case semantic-accuracy
score: the alternate-method answers still sometimes omit the FAQ's backup-method
explanation, despite passing evidence-use review. They preserve the actual TAP
policy uncertainty rather than invent a requirement or exemption. Earlier
development reports include grader false negatives and are preserved separately.
These observations show the remaining same-model review limitation. The policy
file was not changed, and the 25-case suite was not rerun for this extension.

Operational planning is checked separately with
`scripts/check_tool_planning.py --live --delay 30 --output <fresh-path>`. It uses
the real model and production tool loop with discovered MCP schemas but simulated
records. It covers lookup, creation, closure, editing, admin proposals, role
restrictions and missing-detail clarification. It cannot establish real backend
integration correctness; deterministic API and role tests cover those boundaries.
All seven planning scenarios passed in
`evals/reports/tool-planning-20261127.json`. Creation preserved the supplied title,
description and authenticated reporter; editing preserved the replacement text.
No duplicate write was issued. Admin deactivation produced a proposal without a
direct write, an employee request was refused, and incomplete creation requested
clarification. These were simulated operations, not changes to real records.

After restarting the launcher, the database health endpoint on port 8020, Copilot
API on 8011 and Streamlit health endpoint on 8503 each returned HTTP 200.

## Limits

Passing these checks does not guarantee correctness for every wording or policy.
Source support is not source truth or complete question coverage. Policies remain
synthetic, same-model review can share generation errors, external providers can
fail, and user permissions for individual knowledge documents are not implemented.
The suite's content checks are lexical proxies, not human semantic evaluation.
Large-scale deployment, full offline operation and comprehensive prompt-injection
isolation remain outside this development repair.
