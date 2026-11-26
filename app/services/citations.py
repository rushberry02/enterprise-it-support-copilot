"""Recognize supported citation labels without inventing or repairing attribution."""
import re


def citation_numbers(answer):
    references = set()
    for ascii_block, unicode_block in re.findall(r'\[([^\[\]【】]+)\]|【([^\[\]【】]+)】', answer):
        block = ascii_block or unicode_block
        if not re.match(r'Sources?\s+\d', block, re.I):
            continue
        numbers = re.sub(r'\bSources?\s*', '', block, flags=re.I)
        if re.fullmatch(r'\d+(?:(?:\s*[,;&]\s*|\s+and\s+)\d+)*\s*', numbers, re.I):
            references.update(int(number) for number in re.findall(r'\d+', numbers))
    return references


def citation_validation(answer, source_count, finish_reason):
    """Explain rejection without exposing the model's answer or changing the gate."""
    references = citation_numbers(answer or '')
    reasons = []
    if not answer or not answer.strip():
        reasons.append('empty_answer')
    if not references:
        reasons.append('missing_citation_labels')
    if references - set(range(1, source_count + 1)):
        reasons.append('unknown_source_ids')
    if finish_reason != 'stop':
        reasons.append('incomplete_generation')
    return {'accepted': not reasons, 'rejection_reasons': reasons,
            'referenced_source_ids': sorted(references), 'supplied_source_count': source_count}


def validate_generated_answer(answer, source_count, finish_reason):
    return citation_validation(answer, source_count, finish_reason)['accepted']


def unsourced_answer(diagnostics=None):
    reasons = (diagnostics or {}).get('validation', {}).get('rejection_reasons', [])
    verification = (diagnostics or {}).get('claim_verification', {})
    if 'incomplete_generation' in reasons:
        detail = 'The AI response was interrupted before it completed.'
    elif 'invalid_citation_output' in reasons:
        detail = 'The AI response did not follow the required answer format.'
    elif verification.get('rejection_reasons') == ['verification_error']:
        detail = 'The evidence check could not complete reliably.'
    else:
        detail = 'Some generated details could not be supported by the cited passages.'
    return {'answer': detail + ' I have withheld that answer. Could you narrow the question or try again later?',
            'sources': [], 'grounded': False}


def reference_passages(sources, texts):
    """Expose only supplied text, separately from unverified generated claims."""
    return [{**source, 'text': text} for source, text in zip(sources, texts)
            if isinstance(text, str) and text.strip()][:3]
