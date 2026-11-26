"""Safe generation evidence: counts, digests and rejection codes, never content."""
from hashlib import sha256
from contextlib import contextmanager
from contextvars import ContextVar
import re
from app.services.citations import citation_validation
from app.services.stage_diagnostics import stage
from app.services.cited_output import render_cited_output
from app.services.claim_verifier import verify_claims

_keywords = ContextVar('generation_diagnostic_keywords', default=())


@contextmanager
def probe_generation(keywords):
    """Evaluation-only lexical probes; never retain the candidate's contents."""
    token = _keywords.set(tuple(keywords))
    try:
        yield
    finally:
        _keywords.reset(token)


def assess_generation(response, context, source_count, source_kind, requested_max_tokens, source_texts, *, question=None):
    choice = response.choices[0]
    raw = choice.message.content or ''
    finish = choice.finish_reason
    usage = getattr(response, 'usage', None)
    details = getattr(usage, 'completion_tokens_details', None)
    def count(obj, name):
        value = getattr(obj, name, None)
        return value if type(value) is int and value >= 0 else None
    with stage('citation_safeguard', component=source_kind, llm=True) as event:
        answer, formatting = render_cited_output(raw, source_count)
        validation = citation_validation(answer, source_count, finish)
        if formatting['error']:
            validation['accepted'] = False
            validation['rejection_reasons'].append('invalid_citation_output')
        if event is not None:
            event['retry_count'] = 0
            event['timeout_seconds'] = None
            event['execution'] = 'local_validation'
            if not validation['accepted']:
                event['status'] = 'rejected'
                event['rejection_reasons'] = validation['rejection_reasons']
    data = {
        'source_kind': source_kind,
        'finish_reason': finish if finish in {'stop','length','content_filter','tool_calls','function_call'} else 'unknown',
        'candidate_characters': len(raw),
        'candidate_sha256': sha256(raw.encode()).hexdigest(),
        'rendered_characters': len(answer),
        'rendered_sha256': sha256(answer.encode()).hexdigest(),
        'citation_output': formatting,
        'context_characters': len(context),
        'context_sha256': sha256(context.encode()).hexdigest(),
        'prompt_tokens': count(usage, 'prompt_tokens'),
        'completion_tokens': count(usage, 'completion_tokens'),
        'reasoning_tokens': count(details, 'reasoning_tokens'),
        'requested_max_tokens': requested_max_tokens,
        'validation': validation,
    }
    if validation['accepted']:
        verification = verify_claims(raw, source_texts, source_kind, question=question)
        data['claim_verification'] = verification
        if not verification['accepted']:
            validation['accepted'] = False
            validation['rejection_reasons'].append('claim_verification_failed')
    else:
        data['claim_verification'] = {'accepted': False, 'status': 'not_run',
                                      'rejection_reasons': [], 'request_count': 0}
    if _keywords.get():
        data['literal_expected_keyword_presence'] = {
            keyword: bool(re.search(r'(?<!\w)' + re.escape(keyword) + r'(?!\w)', answer, re.I))
            for keyword in _keywords.get()
        }
    return answer, data


def assess_with_revision(response, context, source_texts, source_kind, requested_max_tokens, client, messages, response_format, *, question=None):
    """One evidence-bound revision for semantic rejection, never a retry loop."""
    answer, initial = assess_generation(response, context, len(source_texts), source_kind,
                                        requested_max_tokens, source_texts, question=question)
    verification = initial.get('claim_verification', {})
    reasons = set(verification.get('rejection_reasons', []))
    if (initial['validation']['accepted'] or not verification.get('verdicts')
            or not reasons or not reasons <= {'unsupported', 'insufficient_evidence', 'available_evidence_omitted'}
            or initial['validation']['rejection_reasons'] != ['claim_verification_failed']):
        return answer, initial

    revision = {'attempted': True, 'status': 'running',
                'initial_verification': verification,
                'initial_prompt_tokens': initial.get('prompt_tokens'),
                'initial_completion_tokens': initial.get('completion_tokens')}
    revised_messages = [*messages,
        {'role': 'assistant', 'content': response.choices[0].message.content},
        {'role': 'user', 'content': (
            'The evidence check rejected these claim IDs: '
            + ', '.join(str(v['claim_id']) for v in verification['verdicts'] if v['verdict'] != 'supported')
            + '. Useful evidence omitted from the answer is in these source IDs: '
            + ', '.join(str(i) for i in verification.get('answer_quality', {}).get('omitted_source_ids', []))
            + '. Return a corrected COMPLETE claims JSON answer to the CURRENT request, using only '
            'the SAME supplied passages. For rejected claims, remove unstated facts, preserve source '
            'conditions and cite the passages that actually support them. Prefer concise statements '
            'close to the evidence. Remove a claim if no supported correction is possible. Never '
            'invent policy, deadlines, actions or citations to make it pass. Preserve useful supported '
            'guidance: explain what IS established before mentioning a narrowly scoped missing detail. '
            'Do not replace a partly answerable request with a blanket absence claim. '
            'Return {"claims":[]} if nothing can be supported. This is the only correction pass.'
        )},
    ]
    try:
        with stage('answer_generation', component=source_kind + '_revision', llm=True):
            revised = client.chat.completions.create(messages=revised_messages, temperature=0,
                max_tokens=requested_max_tokens, response_format=response_format)
    except Exception as error:
        revision.update(status='error', failure_code='revision_generation_failed')
        status = getattr(error, 'status_code', None)
        if type(status) is int:
            revision['http_status'] = status
        initial['revision'] = revision
        return answer, initial
    revised_answer, diagnostics = assess_generation(revised, context, len(source_texts), source_kind,
                                                    requested_max_tokens, source_texts, question=question)
    revision['status'] = 'accepted' if diagnostics['validation']['accepted'] else 'rejected'
    diagnostics['revision'] = revision
    return revised_answer, diagnostics
