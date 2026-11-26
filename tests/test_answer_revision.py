"""One correction pass can improve support; failure never releases bad claims."""
from contextlib import redirect_stdout
import io
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from app.services import answer_generator, web_answer_generator, claim_verifier


def response(payload):
    return SimpleNamespace(model='fixture', usage=None, choices=[SimpleNamespace(finish_reason='stop',
        message=SimpleNamespace(content=json.dumps(payload)))])


def review(supported):
    return response({'answer_quality': {'uses_available_evidence': True, 'omitted_evidence': []},
                     'verdicts':[{'claim_id':1, 'verdict':'supported' if supported else 'unsupported',
                                 'evidence':[{'source_id':1,'excerpt':'Report the lost device.'}] if supported else []}]})


class AnswerRevisionTests(unittest.TestCase):
    def setUp(self):
        self.initial = response({'claims':[{'text':'IT guarantees a replacement in one hour.', 'source_ids':[1]}]})
        self.corrected = response({'claims':[{'text':'Report the lost device.', 'source_ids':[1]}]})

    def inputs(self):
        return [(answer_generator,answer_generator.generate_answer,[{'text':'Report the lost device.','id':'one'}]),
                (web_answer_generator,web_answer_generator.generate_web_answer,[{'content':'Report the lost device.'}])]

    def test_corrected_answer_is_verified_again_for_both_paths(self):
        for module, generate, sources in self.inputs():
            with self.subTest(module=module.__name__), patch.object(module.client.chat.completions,'create',side_effect=[self.initial,self.corrected]) as create, \
                 patch.object(claim_verifier.client.chat.completions,'create',side_effect=[review(False),review(True)]) as verify, redirect_stdout(io.StringIO()):
                result=generate('Lost device?',sources)
            self.assertEqual(create.call_count,2)
            self.assertEqual(verify.call_count,2)
            self.assertNotIn('guarantees',result['answer'])
            self.assertIn('Report the lost device.',result['answer'])
            self.assertEqual(result['generation_diagnostics']['revision']['status'],'accepted')
            self.assertIn('only correction pass',create.call_args.kwargs['messages'][-1]['content'])

    def test_second_rejection_withholds_entire_answer_without_third_attempt(self):
        with patch.object(answer_generator.client.chat.completions,'create',return_value=self.initial) as create, \
             patch.object(claim_verifier.client.chat.completions,'create',return_value=review(False)) as verify, redirect_stdout(io.StringIO()):
            result=answer_generator.generate_answer('Lost device?',[{'text':'Report the lost device.'}])
        self.assertEqual(create.call_count,2)
        self.assertEqual(verify.call_count,2)
        self.assertFalse(result['grounded'])
        self.assertEqual(result['sources'],[])
        self.assertNotIn('guarantees',json.dumps(result))
        self.assertEqual(result['generation_diagnostics']['revision']['status'],'rejected')

    def test_verifier_timeout_does_not_trigger_revision_or_retry(self):
        with patch.object(answer_generator.client.chat.completions,'create',return_value=self.initial) as create, \
             patch.object(claim_verifier.client.chat.completions,'create',side_effect=TimeoutError('private')) as verify, redirect_stdout(io.StringIO()):
            result=answer_generator.generate_answer('Lost device?',[{'text':'Report the lost device.'}])
        create.assert_called_once()
        verify.assert_called_once()
        self.assertFalse(result['grounded'])
        self.assertNotIn('revision',result['generation_diagnostics'])

    def test_revision_provider_failure_keeps_original_candidate_withheld(self):
        with patch.object(answer_generator.client.chat.completions,'create',side_effect=[self.initial,TimeoutError('private')]) as create, \
             patch.object(claim_verifier.client.chat.completions,'create',return_value=review(False)) as verify, redirect_stdout(io.StringIO()):
            result=answer_generator.generate_answer('Lost device?',[{'text':'Report the lost device.'}])
        self.assertEqual(create.call_count,2)
        verify.assert_called_once()
        self.assertFalse(result['grounded'])
        self.assertNotIn('private',json.dumps(result))
        self.assertEqual(result['generation_diagnostics']['revision']['status'],'error')
