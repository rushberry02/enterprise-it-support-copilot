"""Controlled semantic verdicts and fail-closed integration; no live quality claim."""
from contextlib import redirect_stdout
import io
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from app.services import claim_verifier, answer_generator, web_answer_generator
from app.services.stage_diagnostics import capture_stages


def response(payload, finish='stop'):
    return SimpleNamespace(model='verification-fixture', usage=SimpleNamespace(prompt_tokens=50, completion_tokens=20),
                           choices=[SimpleNamespace(message=SimpleNamespace(content=payload if isinstance(payload, str) else json.dumps(payload)),
                                                    finish_reason=finish)])


def verdict(number=1, value='supported', source=1, excerpt='Valid for 8 hours.'):
    return {'claim_id': number, 'verdict': value, 'evidence':
            [{'source_id': source, 'excerpt': excerpt}] if value == 'supported' else []}


class ClaimVerificationTests(unittest.TestCase):
    def setUp(self):
        tripwire = patch('socket.socket.connect', side_effect=AssertionError('Network forbidden'))
        tripwire.start()
        self.addCleanup(tripwire.stop)
        self.raw = json.dumps({'claims': [{'text': 'The pass lasts 8 hours.', 'source_ids': [1]}]})
        self.sources = ['Valid for 8 hours.', 'Unrelated private passage.']

    def verify(self, rows=None, raw=None, finish='stop'):
        with patch.object(claim_verifier.client.chat.completions, 'create',
                          return_value=response({'verdicts': rows if rows is not None else [verdict()]}, finish)) as request:
            result = claim_verifier.verify_claims(raw or self.raw, self.sources, 'internal')
        return result, request

    def test_supported_claim_uses_only_its_cited_passages_and_one_request(self):
        result, request = self.verify()
        self.assertTrue(result['accepted'])
        request.assert_called_once()
        body = json.loads(request.call_args.kwargs['messages'][1]['content'])
        self.assertEqual(body['claims'][0]['passages'], [{'source_id': 1, 'text': self.sources[0]}])
        self.assertNotIn(self.sources[1], str(request.call_args))
        self.assertEqual(result['prompt_tokens'], 50)
        self.assertEqual(result['request_count'], 1)

    def test_one_unsupported_or_insufficient_claim_rejects_entire_answer(self):
        raw = json.dumps({'claims': [{'text': 'Eight hours.', 'source_ids': [1]},
                                     {'text': 'Unlimited reuse.', 'source_ids': [1]}]})
        for value in ('unsupported', 'insufficient_evidence'):
            result, _ = self.verify([verdict(), verdict(2, value)], raw)
            self.assertFalse(result['accepted'])
            self.assertEqual(result['rejection_reasons'], [value])

    def test_multiple_claims_are_batched_but_have_separate_evidence(self):
        raw = json.dumps({'claims': [{'text': 'Eight hours.', 'source_ids': [1]},
                                     {'text': 'Second fact.', 'source_ids': [2]}]})
        result, request = self.verify([verdict(), verdict(2, source=2, excerpt=self.sources[1])], raw)
        self.assertTrue(result['accepted'])
        request.assert_called_once()
        items = json.loads(request.call_args.kwargs['messages'][1]['content'])['claims']
        self.assertEqual([p['source_id'] for p in items[1]['passages']], [2])

    def test_invalid_missing_duplicate_or_fabricated_verdicts_fail_closed(self):
        cases = [[], [verdict(), verdict()], [verdict(True)], [verdict(2)],
                 [verdict(value='maybe')], [verdict(source=2, excerpt=self.sources[1])],
                 [verdict(excerpt='Invented evidence')], [verdict(excerpt='')],
                 [{'claim_id': 1, 'verdict': 'supported', 'evidence': []}],
                 [{'claim_id': 1, 'verdict': 'unsupported', 'evidence': [{'source_id': 1, 'excerpt': self.sources[0]}]}]]
        for rows in cases:
            with self.subTest(rows=rows):
                result, _ = self.verify(rows)
                self.assertFalse(result['accepted'])
                self.assertEqual(result['rejection_reasons'], ['verification_error'])

    def test_invalid_json_shape_and_truncation_fail_closed(self):
        for payload, finish in [('{bad', 'stop'), ([], 'stop'), ({'verdicts': {}}, 'stop'),
                                ({'verdicts': [verdict()]}, 'length')]:
            with self.subTest(payload=payload), patch.object(claim_verifier.client.chat.completions, 'create',
                                                            return_value=response(payload, finish)):
                self.assertFalse(claim_verifier.verify_claims(self.raw, self.sources, 'web')['accepted'])

    def test_provider_failure_is_withheld_without_retry_or_private_error(self):
        records = []
        with patch.object(claim_verifier.client.chat.completions, 'create', side_effect=TimeoutError('private-error')) as request, capture_stages(records):
            result = claim_verifier.verify_claims(self.raw, self.sources, 'web')
        request.assert_called_once()
        self.assertFalse(result['accepted'])
        self.assertEqual(records[0]['status'], 'error')
        self.assertNotIn('private-error', json.dumps(result) + json.dumps(records))

    def test_legacy_inline_answer_is_verified_in_full(self):
        raw = 'The pass lasts 8 hours [Source 1]. An additional assertion.'
        result, request = self.verify([verdict(value='insufficient_evidence')], raw)
        self.assertFalse(result['accepted'])
        item = json.loads(request.call_args.kwargs['messages'][1]['content'])['claims'][0]
        self.assertEqual(item['text'], raw)
        self.assertEqual(result['mode'], 'inline')

    def test_diagnostics_never_store_claims_passages_or_excerpts(self):
        result, _ = self.verify()
        serialized = json.dumps(result)
        self.assertNotIn('The pass lasts', serialized)
        for source in self.sources:
            self.assertNotIn(source, serialized)
        self.assertNotIn('excerpt', serialized)

    def test_internal_and_web_generators_enforce_real_verifier_gate(self):
        for module, generate, inputs in [
            (answer_generator, answer_generator.generate_answer, [{'id': 'one', 'text': self.sources[0]}]),
            (web_answer_generator, web_answer_generator.generate_web_answer, [{'content': self.sources[0]}])]:
            for value in ('supported', 'unsupported', 'insufficient_evidence'):
                with self.subTest(module=module.__name__, value=value), \
                     patch.object(module.client.chat.completions, 'create', return_value=response(json.loads(self.raw))) as generation, \
                     patch.object(claim_verifier.client.chat.completions, 'create', return_value=response({'verdicts': [verdict(value=value)],
                         'answer_quality': {'uses_available_evidence': True, 'omitted_evidence': []}})) as verification, \
                     redirect_stdout(io.StringIO()):
                    result = generate('How long?', inputs)
                self.assertEqual(generation.call_count, 1 if value == 'supported' else 2)
                self.assertEqual(verification.call_count, 1 if value == 'supported' else 2)
                self.assertEqual(result.get('grounded', True), value == 'supported')
                if value != 'supported':
                    self.assertEqual(result['sources'], [])
                    self.assertNotIn('The pass lasts', result['answer'])
                    self.assertEqual(result['generation_diagnostics']['validation']['rejection_reasons'], ['claim_verification_failed'])

    def test_bad_citations_skip_verification(self):
        for raw, finish in [('No citation', 'stop'), (self.raw, 'length'),
                            (json.dumps({'claims': [{'text': 'Claim', 'source_ids': [99]}]}), 'stop')]:
            with patch.object(answer_generator.client.chat.completions, 'create', return_value=response(raw, finish)), \
                 patch.object(claim_verifier.client.chat.completions, 'create') as verifier, redirect_stdout(io.StringIO()):
                result = answer_generator.generate_answer('Help?', [{'text': self.sources[0]}])
            verifier.assert_not_called()
            self.assertFalse(result['grounded'])

    def test_web_verification_cannot_see_text_omitted_from_generation(self):
        visible = 'A' * 4000
        raw = {'claims': [{'text': 'Hidden claim.', 'source_ids': [1]}]}
        with patch.object(web_answer_generator.client.chat.completions, 'create', return_value=response(raw)), \
             patch.object(claim_verifier.client.chat.completions, 'create', return_value=response({'verdicts': [verdict(value='insufficient_evidence')]})) as verifier:
            result = web_answer_generator.generate_web_answer('Help?', [{'content': visible + 'SECRET_SUFFIX'}])
        self.assertNotIn('SECRET_SUFFIX', str(verifier.call_args))
        self.assertFalse(result['grounded'])
