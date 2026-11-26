"""Knowledge guidance cannot be swallowed by the operational MCP planner."""
from contextlib import redirect_stdout
import io
import json
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage, HumanMessage
from app.agent.graph import workflow
from app.agent.meridian import ALLOWED_TOOLS, MeridianContext, meridian_node, route_after_meridian, run_tool_loop
from app.api.main import app


class KnowledgeRoutingTests(unittest.TestCase):
    def test_structured_handoff_routes_guidance_with_operational_history(self):
        history = [HumanMessage(content='Create a support ticket'), AIMessage(content='Ticket 123 created')]
        for question in ('what to do if i lost my assigned device',
                         'and what to do if i lost my assigned device',
                         'How do I recover MFA?', 'I want to know how to recover MFA',
                         'What is our VPN policy?', 'How do I create a support ticket?'):
            for role in ('employee', 'admin'):
                with self.subTest(question=question, role=role), \
                     patch.dict('os.environ', {'MERIDIAN_MCP_ENABLED': 'true'}), \
                     patch('app.agent.meridian._run', new=AsyncMock(return_value={'meridian_handled':False, 'meridian_tools':[]})) as planner:
                    result = meridian_node({'question': question, 'messages': history + [HumanMessage(content=question)]},
                                           SimpleNamespace(context=MeridianContext(operator_role=role)))
                planner.assert_awaited_once()
                self.assertEqual(route_after_meridian(result), 'retrieve')
                self.assertEqual(result['meridian_tools'], [])
                self.assertNotIn('answer', result)

    def test_actions_lookups_and_mixed_requests_remain_operational(self):
        questions = ('Create a ticket for my lost laptop', 'Close my ticket', 'Show my devices',
                     'What is my ticket status?', 'What is my assigned device?',
                     'What are my devices?', 'What is employee 32 department?',
                     'What should I do if I lost my device? Also create a ticket for me.',
                     'What should I do if I lost my device and create a ticket for me',
                     'How do I recover MFA? Then could you create a ticket?',
                     'Deactivate employee 32', 'deactivate it right now', 'yes')
        for question in questions:
            with self.subTest(question=question), patch.dict('os.environ', {'MERIDIAN_MCP_ENABLED':'true'}), \
                 patch('app.agent.meridian._run', new=AsyncMock(return_value={'meridian_handled':True, 'answer':'Fixture'})) as planner:
                result=meridian_node({'question':question}, SimpleNamespace(context=MeridianContext(operator_role='admin')))
                planner.assert_awaited_once()
                self.assertEqual(route_after_meridian(result),'save_response')

    def test_real_api_graph_with_mcp_enabled_reaches_retrieval_and_generation(self):
        question = 'what to do if i lost my assigned device'
        chunk = {'id': 'incident-1', 'text': 'Report a lost device immediately.',
                 'source': 'phishing_and_security_incident_reporting.md'}
        search = Mock(return_value=[chunk])
        answer = {'answer': 'Report a lost device immediately. [Source 1]',
                  'sources': [{'source_id': 1, 'document': chunk['source'], 'chunk_id': chunk['id']}]}
        grade = {'relevant': True, 'relevant_chunks': [chunk], 'chunk_grades': []}
        with patch.dict('os.environ', {'MERIDIAN_MCP_ENABLED': 'true'}), \
             patch.dict('sys.modules', {'app.retrieval.search_knowledge': SimpleNamespace(search_knowledge=search)}), \
             patch('app.agent.meridian._run', new=AsyncMock(return_value={'meridian_handled':False,'meridian_tools':[]})) as planner, \
             patch('app.agent.graph.grade_retrieval', return_value=grade), \
             patch('app.agent.graph.generate_answer', return_value=answer) as generate, \
             patch('app.api.main.agent', workflow.compile()), \
             patch('app.api.main.history.is_archived', return_value=False), \
             patch('app.api.main.backend_request', return_value={'id': 1, 'employee_id': 32, 'role': 'employee'}), \
             redirect_stdout(io.StringIO()), TestClient(app) as client:
            result = client.post('/ask', json={'question': question}, headers={'Authorization': 'Bearer fixture'})
        planner.assert_awaited_once()
        search.assert_called_once()
        generate.assert_called_once()
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()['status'], 'answered')
        self.assertEqual(result.json()['sources'][0]['document'], chunk['source'])


class KnowledgePlannerReplyTests(unittest.IsolatedAsyncioTestCase):
    def session(self):
        tools=[SimpleNamespace(name=name,description='',inputSchema={'type':'object'}) for name in ALLOWED_TOOLS]
        return SimpleNamespace(list_tools=AsyncMock(return_value=SimpleNamespace(tools=tools)), call_tool=AsyncMock())

    async def test_structured_knowledge_handoff_is_independent_of_question_phrasing(self):
        for question in ('My screen keeps flickering', 'need help with mail', 'lost laptop', 'Describe company policy'):
            session=self.session()
            model=AsyncMock(return_value={'tool_calls':[{'id':'handoff','function':{'name':'knowledge_base_lookup','arguments':'{}'}}]})
            result=await run_tool_loop(session,model,question,'')
            self.assertFalse(result['meridian_handled'])
            session.call_tool.assert_not_awaited()

    async def test_unexecuted_operation_cannot_be_claimed_successful_in_prose(self):
        session=self.session()
        result=await run_tool_loop(session,AsyncMock(return_value={'content':'Ticket 999 created successfully'}),'Create a ticket','')
        self.assertFalse(result['meridian_handled'])
        self.assertNotIn('answer',result)
        session.call_tool.assert_not_awaited()

    async def test_identity_read_does_not_allow_a_free_text_policy_deflection(self):
        session=self.session()
        session.call_tool.return_value=SimpleNamespace(isError=False,content=[SimpleNamespace(type='text',text='{"id":32}')])
        model=AsyncMock(side_effect=[{'tool_calls':[{'id':'identity','function':{'name':'get_current_employee','arguments':'{}'}}]},
                                    {'content':'For policies, please consult the knowledge base.'}])
        result=await run_tool_loop(session,model,'Need help with company policy','')
        self.assertFalse(result['meridian_handled'])
        self.assertNotIn('answer',result)
        session.call_tool.assert_awaited_once()

    async def test_operation_summary_cannot_invent_results_without_a_tool_observation(self):
        session=self.session()
        model=AsyncMock(side_effect=[{'tool_calls':[{'id':'fake','function':{'name':'summarize_operations','arguments':'{"answer":"Ticket 999 created"}'}}]},
                                    {'tool_calls':[{'id':'handoff','function':{'name':'knowledge_base_lookup','arguments':'{}'}}]}])
        result=await run_tool_loop(session,model,'Help with my laptop','')
        self.assertFalse(result['meridian_handled'])
        self.assertNotIn('999',json.dumps(result))
        session.call_tool.assert_not_awaited()

    async def test_structured_handoff_after_write_keeps_result_without_repeating(self):
        session=self.session()
        session.call_tool.return_value=SimpleNamespace(isError=False,content=[SimpleNamespace(type='text',text='Ticket 123 created')])
        model=AsyncMock(side_effect=[{'tool_calls':[{'id':'write','function':{'name':'create_ticket','arguments':'{"employee_id":32}'}}]},
                                    {'tool_calls':[{'id':'handoff','function':{'name':'knowledge_base_lookup','arguments':'{}'}}]}])
        result=await run_tool_loop(session,model,'Create a ticket','')
        self.assertTrue(result['meridian_handled'])
        self.assertIn('123',result['answer'])
        session.call_tool.assert_awaited_once()

    async def test_free_text_knowledge_deflection_hands_back_to_retrieval(self):
        tools = [SimpleNamespace(name=name, description='', inputSchema={'type': 'object'}) for name in ALLOWED_TOOLS]
        session = SimpleNamespace(list_tools=AsyncMock(return_value=SimpleNamespace(tools=tools)), call_tool=AsyncMock())
        model = AsyncMock(return_value={'content': 'Please consult the internal IT knowledge base or submit a support ticket.'})
        result = await run_tool_loop(session, model, 'What to do if I lost my assigned device?', '')
        self.assertFalse(result['meridian_handled'])
        self.assertNotIn('answer', result)
        session.call_tool.assert_not_awaited()
