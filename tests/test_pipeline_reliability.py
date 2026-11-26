"""Cross-cutting contracts: context, fresh state, evidence, UI and web filtering."""
from contextlib import redirect_stdout
import io
import json
import socket
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from langchain_core.messages import HumanMessage, AIMessage
from app.agent import graph, web_result_grader, question_classifier
from app.api.main import app
from app.ingestion.chunk_documents import extract_section
from app.services import answer_generator
from app.services.model_output import ModelOutputError


def completion(payload, finish='stop'):
    return SimpleNamespace(model='fixture', usage=None, choices=[SimpleNamespace(finish_reason=finish,
        message=SimpleNamespace(content=payload if isinstance(payload, str) else json.dumps(payload)))])


class PipelineReliabilityTests(unittest.TestCase):
    def setUp(self):
        original_connect = socket.socket.connect
        def connect(sock, address):
            if isinstance(address, tuple) and address[0] in {'127.0.0.1', '::1'}:
                return original_connect(sock, address)  # Windows asyncio socketpair.
            raise AssertionError('External network forbidden')
        tripwire = patch('socket.socket.connect', new=connect)
        tripwire.start()
        self.addCleanup(tripwire.stop)

    def test_current_question_is_primary_and_auxiliary_history_is_bounded(self):
        question = 'What should I do about my lost assigned laptop?'
        state = {'question': question, 'messages': [HumanMessage(content='MFA ' * 4000),
            AIMessage(content='old answer ' * 4000), HumanMessage(content=question)]}
        search = Mock(return_value=[])
        with patch.dict('sys.modules', {'app.retrieval.search_knowledge':SimpleNamespace(search_knowledge=search)}):
            result = graph.retrieve_documents(state)
        self.assertEqual(search.call_args.args[0], question)
        self.assertEqual(len(search.call_args.kwargs['additional_queries']), 1)
        self.assertLess(len(result['contextual_question']), 2200)
        self.assertNotIn('What company policy applies to the issue described?', str(search.call_args))

    def test_new_turn_clears_stale_evidence_without_erasing_history(self):
        history = [HumanMessage(content='Earlier question'), AIMessage(content='Earlier response')]
        state = {'question':'Show my devices', 'messages':history, 'retrieved_chunks':[{'text':'old policy'}],
                 'grading_result':{'relevant':True}, 'sources':[{'document':'old.md'}],
                 'reference_passages':[{'text':'old passage'}], 'classification':{'category':'other'},
                 'admin_proposal':{'operation':'old'}, 'generation_diagnostics':{'old':True}}
        state.update(graph.credential_boundary(state))
        self.assertEqual(state['messages'], history)
        for key in ('retrieved_chunks', 'sources', 'reference_passages'):
            self.assertEqual(state[key], [])
        for key in ('grading_result', 'classification', 'generation_diagnostics'):
            self.assertEqual(state[key], {})
        self.assertIsNone(state['admin_proposal'])

    def test_only_individually_relevant_web_results_reach_generation(self):
        results = [{'content':'unrelated'}, {'content':'useful'}, {'content':'irrelevant'}]
        with patch.object(web_result_grader.client.chat.completions, 'create',
                          return_value=completion({'grades':[{'index':2,'relevant':False}, {'index':0,'relevant':False}, {'index':1,'relevant':True}]})):
            grade = web_result_grader.grade_web_results('Help?', results)
        self.assertEqual(grade['relevant_results'], [results[1]])
        self.assertIs(grade['relevant_results'][0], results[1])
        with patch('app.agent.graph.grade_web_results', return_value=grade), redirect_stdout(io.StringIO()):
            update = graph.grade_web_results_node({'question':'Help?', 'web_results':results})
        self.assertEqual(update['web_results'], [results[1]])

    def test_web_and_classifier_contract_failures_are_safe_and_typed(self):
        for payload in ('private-output-fragment', [], {'grades':[{'index':True,'relevant':True}]}, {'grades':[]}):
            with self.subTest(payload=payload), patch.object(web_result_grader.client.chat.completions, 'create', return_value=completion(payload)):
                with self.assertRaises(ModelOutputError) as caught:
                    web_result_grader.grade_web_results('Help?', [{'content':'source'}])
                self.assertNotIn('private-output-fragment', str(caught.exception))
        with patch.object(question_classifier.client.chat.completions, 'create', return_value=completion('private-output-fragment')):
            with self.assertRaises(ModelOutputError) as caught:
                question_classifier.classify_question('Help?')
        self.assertNotIn('private-output-fragment', str(caught.exception))

    def test_rejected_claims_are_withheld_but_exact_supplied_passages_are_separate(self):
        text = 'Report the lost device to Security.'
        raw = {'claims':[{'text':'Invented replacement guarantee within one hour.', 'source_ids':[1]}]}
        with patch.object(answer_generator.client.chat.completions, 'create', return_value=completion(raw)), \
             patch('app.services.generation_diagnostics.verify_claims', return_value={'accepted':False, 'rejection_reasons':['unsupported']}), \
             redirect_stdout(io.StringIO()):
            result = answer_generator.generate_answer('Lost device?', [{'id':'one','source':'incident.md','text':text}])
        self.assertFalse(result['grounded'])
        self.assertEqual(result['sources'], [])
        self.assertNotIn('replacement guarantee', json.dumps(result))
        self.assertEqual(result['reference_passages'][0]['text'], text)
        state={'answer':result['answer'], 'status':'insufficient_context', 'sources':[], 'reference_passages':result['reference_passages']}
        message=graph.save_response(state)['messages'][0]
        self.assertEqual(message.additional_kwargs['reference_passages'][0]['text'], text)

    def test_accepted_answer_returns_only_cited_source_ids_without_renumbering(self):
        raw={'claims':[{'text':'Supported detail.', 'source_ids':[2]}]}
        with patch.object(answer_generator.client.chat.completions,'create',return_value=completion(raw)), \
             patch('app.services.generation_diagnostics.verify_claims',return_value={'accepted':True}), redirect_stdout(io.StringIO()):
            result=answer_generator.generate_answer('Help?', [{'id':'one','text':'Other.'},{'id':'two','text':'Supported detail.'}])
        self.assertEqual([s['source_id'] for s in result['sources']], [2])
        self.assertIn('[Source 2]',result['answer'])

    def test_invalid_model_output_returns_safe_503(self):
        with TestClient(app) as client, patch('app.api.main.backend_request',return_value={'id':1,'employee_id':32,'role':'employee'}), \
             patch('app.api.main.agent.invoke',side_effect=ModelOutputError('local-contract-code')):
            response=client.post('/ask',json={'question':'Help?'},headers={'Authorization':'Bearer fixture'})
        self.assertEqual(response.status_code,503)
        self.assertEqual(response.headers['x-copilot-error'],'invalid_model_output')
        self.assertNotIn('local-contract-code',response.text)

    def test_request_audit_has_metadata_without_question_or_credentials(self):
        question='Private employee@example.invalid account question'
        with TestClient(app) as client, patch('app.api.main.backend_request',return_value={'id':1,'employee_id':32,'role':'employee'}), \
             patch('app.api.main.agent.invoke',return_value={'answer':'Fixture','sources':[],'status':'answered'}), \
             self.assertLogs('uvicorn.error',level='INFO') as audit:
            response=client.post('/ask',json={'question':question,'request_id':'safe-request'},headers={'Authorization':'Bearer private-token'})
        self.assertEqual(response.status_code,200)
        text=' '.join(audit.output)
        self.assertIn('safe-request',text)
        self.assertNotIn(question,text)
        self.assertNotIn('employee@example.invalid',text)
        self.assertNotIn('private-token',text)

    def test_continuation_chunk_uses_its_starting_section_not_the_next_heading(self):
        text='# Recovery\n\n## Getting Back In\n\nA pass lasts eight hours.\n\n## While Traveling\n\nCall IT.'
        start=text.index('A pass')
        self.assertEqual(extract_section(text,start,text[start:]),'Getting Back In')
        start=text.index('## While Traveling')
        self.assertEqual(extract_section(text,start,text[start:]),'While Traveling')

    def test_reliability_catalog_covers_every_document_and_has_unique_ids(self):
        root=Path(__file__).resolve().parents[1]
        cases=json.loads((root/'evals/reliability_cases.json').read_text(encoding='utf-8'))
        self.assertEqual(len({c['id'] for c in cases}),len(cases))
        from app.evaluation.scoring import DOCUMENT_ID_MAP
        covered={doc for case in cases for doc in case['documents']}
        self.assertEqual(set(DOCUMENT_ID_MAP.values()),covered)
