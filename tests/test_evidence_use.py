"""Question-aware evidence use cannot weaken per-claim citation validation."""
from contextlib import redirect_stdout
import io
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from app.services import answer_generator, claim_verifier


def response(payload):
    return SimpleNamespace(model='fixture', usage=None, choices=[SimpleNamespace(
        finish_reason='stop', message=SimpleNamespace(content=json.dumps(payload)))])


def evaluation(*, useful=True, source=1, excerpt='Owners approve access.'):
    return {'verdicts': [{'claim_id': 1, 'verdict': 'supported', 'evidence': [
        {'source_id': source, 'excerpt': excerpt}]}],
        'answer_quality': {'uses_available_evidence': useful, 'omitted_evidence': [] if useful else [
            {'source_id': 2, 'excerpt': 'No shared passwords.'}]}}


class EvidenceUseTests(unittest.TestCase):
    def setUp(self):
        self.raw = json.dumps({'claims': [{'text': 'Owners approve access.', 'source_ids': [1]}]})
        self.passages = ['Owners approve access.', 'No shared passwords.']
        self.question = 'Who approves access, and may I share a password?'

    def verify(self, payload):
        with patch.object(claim_verifier.client.chat.completions, 'create', return_value=response(payload)) as request:
            result = claim_verifier.verify_claims(self.raw, self.passages, 'internal', question=self.question)
        return result, request

    def test_supported_claim_can_still_omit_available_answer_evidence(self):
        result, request = self.verify(evaluation(useful=False))
        self.assertFalse(result['accepted'])
        self.assertEqual(result['rejection_reasons'], ['available_evidence_omitted'])
        self.assertEqual(result['answer_quality']['omitted_source_ids'], [2])
        request.assert_called_once()
        body = json.loads(request.call_args.kwargs['messages'][1]['content'])
        self.assertEqual(body['quality_context']['current_question'], self.question)
        self.assertEqual(len(body['quality_context']['available_passages']), 2)
        self.assertEqual([p['source_id'] for p in body['claims'][0]['passages']], [1])
        self.assertNotIn('No shared passwords.', json.dumps(result))
        self.assertNotIn('excerpt', json.dumps(result))

    def test_quality_context_cannot_supply_uncited_claim_support(self):
        result, _ = self.verify(evaluation(source=2, excerpt=self.passages[1]))
        self.assertFalse(result['accepted'])
        self.assertEqual(result['failure_code'], 'invalid_excerpt')

    def test_malformed_quality_or_fabricated_omission_fails_closed(self):
        invalid = [None, {}, {'uses_available_evidence': 1, 'omitted_evidence': []},
                   {'uses_available_evidence': False, 'omitted_evidence': []},
                   {'uses_available_evidence': True, 'omitted_evidence': [{'source_id': 2, 'excerpt': self.passages[1]}]},
                   {'uses_available_evidence': False, 'omitted_evidence': [{'source_id': 2, 'excerpt': 'Invented policy.'}]},
                   {'uses_available_evidence': False, 'omitted_evidence': [{'source_id': 99, 'excerpt': self.passages[1]}]}]
        for quality in invalid:
            with self.subTest(quality=quality):
                payload = evaluation()
                payload['answer_quality'] = quality
                result, _ = self.verify(payload)
                self.assertFalse(result['accepted'])
                self.assertEqual(result['rejection_reasons'], ['verification_error'])
        payload = evaluation()
        del payload['answer_quality']
        self.assertFalse(self.verify(payload)[0]['accepted'])

    def test_useful_partial_answer_can_pass_without_inventing_missing_policy(self):
        result, _ = self.verify(evaluation())
        self.assertTrue(result['accepted'])

    def test_omission_triggers_one_correction_and_fresh_quality_check(self):
        corrected = {'claims': [{'text': 'Owners approve access. No shared passwords.', 'source_ids': [1, 2]}]}
        corrected_evaluation = evaluation()
        corrected_evaluation['verdicts'][0]['evidence'].append({'source_id': 2, 'excerpt': self.passages[1]})
        for final_review, expected in ((corrected_evaluation, True), (evaluation(useful=False), False)):
            with self.subTest(expected=expected), \
                 patch.object(answer_generator.client.chat.completions, 'create', side_effect=[response(json.loads(self.raw)), response(corrected)]) as generate, \
                 patch.object(claim_verifier.client.chat.completions, 'create', side_effect=[response(evaluation(useful=False)), response(final_review)]) as verify, \
                 redirect_stdout(io.StringIO()):
                result = answer_generator.generate_answer(self.question, [
                    {'id': str(i), 'text': text} for i, text in enumerate(self.passages)])
            self.assertEqual(generate.call_count, 2)
            self.assertEqual(verify.call_count, 2)
            self.assertEqual(result.get('grounded', True), expected)
            self.assertEqual(result['generation_diagnostics']['revision']['status'], 'accepted' if expected else 'rejected')
            self.assertIn('source IDs: 2', generate.call_args.kwargs['messages'][-1]['content'])
            if not expected:
                self.assertEqual(result['sources'], [])
                self.assertNotIn('Owners approve access.', result['answer'])


if __name__ == '__main__':
    unittest.main()
