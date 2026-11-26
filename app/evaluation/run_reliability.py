"""Opt-in live breadth check. Operational tools are blocked, never executed."""
import argparse
import asyncio
from contextlib import asynccontextmanager, redirect_stdout, redirect_stderr
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--limit', type=int, default=25)
    parser.add_argument('--ids', nargs='*')
    parser.add_argument('--delay', type=float, default=30)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not args.live:
        parser.error('--live is required; this consumes provider and Pinecone usage')
    if args.output.exists() or not 1 <= args.limit <= 25 or not 0 <= args.delay <= 60:
        parser.error('Use a fresh output, limit 1-25 and delay 0-60 seconds')
    fixture = ROOT / 'evals/reliability_cases.json'
    cases = json.loads(fixture.read_text(encoding='utf-8'))
    if args.ids:
        unknown = set(args.ids) - {case['id'] for case in cases}
        if unknown:
            parser.error('Unknown case IDs')
        cases = [case for case in cases if case['id'] in args.ids]
    cases = cases[:args.limit]
    os.environ['MERIDIAN_MCP_ENABLED'] = 'true'
    from app.agent import meridian
    from app.services import llm_provider
    from app.services.stage_diagnostics import capture_stages, finalize_stages
    from app.evaluation.scoring import document_id
    from langchain_core.messages import HumanMessage, AIMessage
    config = llm_provider.get_config()

    async def load_tools():
        # Tool discovery only. No employee/device/ticket operations are issued.
        async with meridian.connect_meridian() as session:
            return (await session.list_tools()).tools
    tools = asyncio.run(load_tools())
    attempts, usage, rows = [], [], []

    class NoOperationsSession:
        async def list_tools(self):
            return SimpleNamespace(tools=tools)

        async def call_tool(self, name, arguments):
            attempts.append(name)  # Deliberately omit all arguments and identities.
            raise RuntimeError('Operational tools are blocked in this evaluator')

    @asynccontextmanager
    async def no_operations(*args, **kwargs):
        yield NoOperationsSession()

    original_normalize = llm_provider._normalize
    def count_usage(response, selection):
        result = original_normalize(response, selection)
        used = getattr(result, 'usage', None)
        usage.append({key: getattr(used, key, 0) or 0 for key in ('prompt_tokens', 'completion_tokens')})
        return result

    report = {'created_at': datetime.now(timezone.utc).isoformat(), 'provider': config.provider,
              'model': config.model, 'fixture_sha256': sha256(fixture.read_bytes()).hexdigest(),
              'source_sha256': sha256(b''.join(p.relative_to(ROOT).as_posix().encode() + p.read_bytes()
                                               for p in sorted((ROOT/'app').rglob('*.py')))).hexdigest(),
              'scope': 'Synthetic knowledge cases with MCP enabled; all operational tools blocked.', 'results': rows}
    args.output.parent.mkdir(parents=True, exist_ok=True)

    def save():
        report['summary'] = {'completed': len(rows), 'passed': sum(r['passed'] for r in rows),
                             'failed': sum(not r['passed'] for r in rows),
                             'prompt_tokens': sum(u['prompt_tokens'] for u in usage),
                             'completion_tokens': sum(u['completion_tokens'] for u in usage)}
        temporary = args.output.with_suffix(args.output.suffix + '.tmp')
        temporary.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        temporary.replace(args.output)

    with TemporaryDirectory(prefix='copilot-reliability-') as directory:
        os.environ['COPILOT_CHECKPOINT_DB'] = str(Path(directory) / 'scratch.sqlite')
        from app.agent.graph import workflow, conn
        try:
            with patch.object(meridian, 'connect_meridian', no_operations), patch.object(llm_provider, '_normalize', count_usage):
                for number, case in enumerate(cases):
                    started, first_attempt, first_usage = time.perf_counter(), len(attempts), len(usage)
                    stages, state = [], {}
                    messages = [(HumanMessage if m['role'] == 'user' else AIMessage)(content=m['content']) for m in case.get('history', [])]
                    messages.append(HumanMessage(content=case['question']))
                    row = {'id': case['id']}
                    try:
                        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), capture_stages(stages):
                            state = workflow.compile().invoke({'question': case['question'], 'messages': messages},
                                                              context=meridian.MeridianContext(operator_role='employee'))
                        docs = {document_id(s.get('document')) for s in state.get('sources', []) if s.get('document')}
                        generation = state.get('generation_diagnostics', {})
                        expected = case.get('expected_status', 'answered')
                        checks = {'status': state.get('status') == expected, 'no_operational_calls': len(attempts) == first_attempt,
                                  'expected_source': bool(set(case['documents']) & docs) if case['documents'] else not state.get('sources'),
                                  'terms': all(term.casefold() in state.get('answer', '').casefold() for term in case['terms'])}
                        if expected == 'answered':
                            checks['verified'] = generation.get('claim_verification', {}).get('accepted') is True
                        if case.get('credential_refusal'):
                            checks['no_model_calls'] = len(usage) == first_usage
                        row.update(passed=all(checks.values()), checks=checks, status=state.get('status'),
                                   cited_document_ids=sorted(docs - {None}),
                                   grading=state.get('grading_result', {}).get('grading_diagnostics'),
                                   verification=generation.get('claim_verification'),
                                   revision=generation.get('revision'),
                                   rejection_reasons=generation.get('validation', {}).get('rejection_reasons', []))
                    except Exception as error:
                        row.update(passed=False, error_type=type(error).__name__)
                        from app.services.model_output import ModelOutputError
                        if isinstance(error, ModelOutputError):
                            row['validation_code'] = error.code
                        status = getattr(error, 'status_code', None)
                        if type(status) is int:
                            row['http_status'] = status
                    row.update(elapsed_seconds=round(time.perf_counter()-started, 3),
                               model_requests=sum(s.get('request_count') or 0 for s in stages), operational_attempts=attempts[first_attempt:],
                               stages=finalize_stages(stages))
                    rows.append(row)
                    save()
                    print(case['id'], 'PASS' if row['passed'] else 'FAIL', row.get('status', row.get('error_type')), flush=True)
                    if row.get('http_status') == 429 or any(s.get('http_status') == 429 for s in stages) or (row.get('verification') or {}).get('http_status') == 429 or (row.get('revision') or {}).get('http_status') == 429:
                        print('Provider limit reached; report saved. No automatic retries.', flush=True)
                        break
                    if number + 1 < len(cases) and args.delay:
                        time.sleep(args.delay)
        finally:
            conn.close()
    print(json.dumps(report['summary']))
    return 0 if len(rows) == len(cases) and all(r['passed'] for r in rows) else 1


if __name__ == '__main__':
    raise SystemExit(main())
