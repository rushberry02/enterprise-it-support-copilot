"""Render attribution explicitly supplied by the model; never assign sources."""
import json
import re


def output_response_format(source_count):
    return constrained_response_format({
        'type': 'object', 'additionalProperties': False, 'required': ['claims'],
        'properties': {'claims': {'type': 'array', 'items': {
            'type': 'object', 'additionalProperties': False, 'required': ['text', 'source_ids'],
            'properties': {'text': {'type': 'string'}, 'source_ids': {'type': 'array',
                'items': {'type': 'integer', 'enum': list(range(1, source_count + 1))}}},
        }}},
    }, 'cited_answer')


def constrained_response_format(schema, name):
    """Use constrained decoding only on explicitly supported provider/models."""
    from app.services.llm_provider import get_config
    config = get_config(require_key=False)
    supported = ((config.provider == 'groq' and config.model in {'openai/gpt-oss-20b', 'openai/gpt-oss-120b'})
                 or (config.provider == 'gemini' and config.model == 'gemini-3.5-flash-lite'))
    if not supported:
        return {'type': 'json_object'}
    return {
        'type': 'json_schema',
        'json_schema': {
            'name': name, 'strict': True, 'schema': schema,
        },
    }


def output_instructions(source_count):
    return (
        '\nNever request, reveal, or repeat secret credentials. Explain recovery or '
        'security policy without asking the user to paste passwords, API keys, or codes. '
        '\nOUTPUT CONTRACT:\nReturn only a JSON object with a claims array. '
        'Each claim must have exactly text (a nonempty string) and source_ids '
        '(a nonempty array of integer IDs from the supplied sources). '
        'Example shape: {"claims":[{"text":"A supported statement.","source_ids":[1]}]}. '
        f'Available IDs are 1 through {source_count}. '
        'Use a few concise claims. Put Markdown inside text, but no citation labels: '
        'the application renders those from source_ids. Include only claims supported '
        'by the referenced source content. Do not add a source just to increase coverage. '
        'When distinct policies apply, explain the relevant constraints and attribute '
        'each to its actual supporting source. Do not invent facts to fill gaps. '
        'Keep each claim focused on one supported point and preserve all source '
        'conditions. Never add an unstated approval, recipient, deadline or procedure. '
        'A question can be partly answerable even when its exact yes/no decision '
        'is not stated. First explain the useful facts, applicable conditions and '
        'exceptions that the passages DO establish. Then identify only the specific '
        'remaining uncertainty. '
        'Prioritize facts matching conditions or alternatives the user explicitly '
        'describes; a generic default procedure alone may miss their actual situation. '
        'Never claim that the knowledge base contains no information when useful '
        'partial evidence exists. Scope uncertainty '
        'to these supplied passages, not the entire knowledge base. Do not infer the '
        'converse of a conditional rule: a requirement under one condition does not '
        'prove either a requirement or an exemption under a different condition. '
        'If no supported claim is possible, return {"claims":[]}.'
    )


def render_cited_output(raw, source_count):
    """Keep already cited Markdown compatible; structured output must validate whole."""
    stripped = raw.lstrip()
    structured = stripped.startswith('{') or re.match(r'^\[\s*(?:[\[{\"]|true\b|false\b|null\b|-?\d|\])', stripped)
    if not structured:
        return raw, {'mode':'inline','error':None}
    try:
        payload = json.loads(raw)
    except (ValueError, TypeError):
        return '', {'mode':'structured','error':'invalid_json'}
    if not isinstance(payload,dict) or set(payload) != {'claims'} or not isinstance(payload['claims'],list):
        return '', {'mode':'structured','error':'invalid_claims_shape'}
    if not payload['claims']:
        return '', {'mode':'structured','error':'no_supported_claims','claim_count':0}
    rendered = []
    for claim in payload['claims']:
        if not isinstance(claim,dict) or set(claim) != {'text','source_ids'} or not isinstance(claim['text'],str) or not claim['text'].strip():
            return '', {'mode':'structured','error':'invalid_claim'}
        ids = claim['source_ids']
        if not isinstance(ids,list) or not ids or any(type(number) is not int or not 1 <= number <= source_count for number in ids):
            return '', {'mode':'structured','error':'invalid_source_ids'}
        # Render only IDs declared on this claim, never other retrieved sources.
        labels = ' '.join(f'[Source {number}]' for number in sorted(set(ids)))
        rendered.append(claim['text'].strip()+' '+labels)
    return '\n\n'.join(rendered), {'mode':'structured','error':None,'claim_count':len(rendered)}
