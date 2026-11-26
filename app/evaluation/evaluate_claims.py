"""Opt-in live comparison of citation-only acceptance and claim verification.

Uses fixed candidate answers and evidence, not an end-to-end RAG benchmark.
"""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path

from app.services.citations import citation_validation
from app.services.cited_output import render_cited_output
from app.services.claim_verifier import verify_claims
from app.services.llm_provider import get_config

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true', help='Allow model calls and provider token usage')
    parser.add_argument('--output', type=Path, default=ROOT / 'evals/reports/claim-verification.json')
    args = parser.parse_args()
    if not args.live:
        parser.error('Pass --live to authorize provider calls; this consumes model tokens.')
    config = get_config()
    fixture = ROOT / 'evals/claim_verification_cases.json'
    cases = json.loads(fixture.read_text(encoding='utf-8'))
    rows = []
    for case in cases:
        raw = json.dumps({'claims': case['claims']})
        answer, formatting = render_cited_output(raw, len(case['sources']))
        baseline = citation_validation(answer, len(case['sources']), 'stop')['accepted'] and not formatting['error']
        verification = verify_claims(raw, case['sources'], case['source_kind'])
        rows.append({'id': case['id'], 'expected_supported': case['expected_supported'],
                     'citation_only_accepted': baseline, 'verification': verification,
                     'correct_decision': verification['accepted'] == case['expected_supported']
                     and 'verification_error' not in verification['rejection_reasons']})
        print(case['id'], 'PASS' if rows[-1]['correct_decision'] else 'FAIL', flush=True)
    supported = [row for row in rows if row['expected_supported']]
    unsupported = [row for row in rows if not row['expected_supported']]
    report = {
        'created_at': datetime.now(timezone.utc).isoformat(),
        'provider': config.provider, 'model': config.model,
        'fixture_sha256': sha256(fixture.read_bytes()).hexdigest(),
        'scope': 'Fixed synthetic candidate/evidence pairs; not live retrieval or general factual accuracy.',
        'summary': {
            'cases': len(rows), 'correct_decisions': sum(row['correct_decision'] for row in rows),
            'citation_only_unsupported_accepted': sum(row['citation_only_accepted'] for row in unsupported),
            'verification_unsupported_accepted': sum(row['verification']['accepted'] for row in unsupported),
            'supported_rejected': sum(not row['verification']['accepted'] for row in supported),
            'verification_errors': sum('verification_error' in row['verification']['rejection_reasons'] for row in rows),
            'total_verification_seconds': round(sum(row['verification']['elapsed_seconds'] for row in rows), 3),
            'prompt_tokens': sum(row['verification'].get('prompt_tokens') or 0 for row in rows),
            'completion_tokens': sum(row['verification'].get('completion_tokens') or 0 for row in rows),
        }, 'results': rows,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report['summary'], indent=2))
    return 0 if all(row['correct_decision'] for row in rows) else 1


if __name__ == '__main__':
    raise SystemExit(main())
