"""A single transient model retry never retries a business operation."""
from contextlib import asynccontextmanager
import json
import unittest
from unittest.mock import AsyncMock, patch
import httpx
from app.services.llm_provider import LLMClient, LLMConfig, LLMProviderError
from app.services.stage_diagnostics import capture_stages, stage

CONFIG = LLMConfig.from_values({'LLM_PROVIDER':'groq','LLM_MODEL':'fixture','GROQ_API_KEY':'private-fixture'})


def payload(content='{"ready":true}', calls=None):
    message={'content':content}
    if calls:
        message['tool_calls']=calls
    return {'model':'fixture','usage':{},'choices':[{'message':message,'finish_reason':'stop'}]}


class ModelRetryTests(unittest.TestCase):
    def test_transient_gateway_failure_retries_same_model_body_once(self):
        original=httpx.Client
        requests=[]
        def handle(request):
            requests.append(json.loads(request.content))
            return httpx.Response(503,json={'error':{}}) if len(requests)==1 else httpx.Response(200,json=payload())
        records=[]
        with patch('app.services.llm_provider.get_config',return_value=CONFIG), \
             patch('app.services.llm_provider.httpx.Client',side_effect=lambda **kw:original(transport=httpx.MockTransport(handle),**kw)), \
             patch('app.services.llm_provider.time.sleep'), capture_stages(records), stage('answer_generation',llm=True):
            LLMClient().chat.completions.create(messages=[{'role':'user','content':'Fixture'}])
        self.assertEqual(requests[0],requests[1])
        self.assertEqual(len(requests),2)
        self.assertEqual(records[0]['request_count'],2)
        self.assertEqual(records[0]['retry_count'],1)

    def test_quota_auth_and_transport_failures_are_not_retried(self):
        original=httpx.Client
        for status in (400,401,429,503):
            requests=[]
            def handle(request):
                requests.append(request)
                return httpx.Response(status,json={'error':{}})
            with self.subTest(status=status), patch('app.services.llm_provider.get_config',return_value=CONFIG), \
                 patch('app.services.llm_provider.httpx.Client',side_effect=lambda **kw:original(transport=httpx.MockTransport(handle),**kw)), \
                 patch('app.services.llm_provider.time.sleep'):
                with self.assertRaises(LLMProviderError):
                    LLMClient().chat.completions.create(messages=[])
            self.assertEqual(len(requests),2 if status==503 else 1)


class AsyncRetrySafetyTests(unittest.IsolatedAsyncioTestCase):
    async def test_retrying_summary_model_request_does_not_repeat_ticket_creation(self):
        from app.agent.meridian import _run
        from test_meridian import FakeSession
        session=FakeSession()
        requests=[]
        original=httpx.AsyncClient
        @asynccontextmanager
        async def connect(*args):
            yield session
        def handle(request):
            requests.append(json.loads(request.content))
            if len(requests)==1:
                return httpx.Response(200,json=payload(None,[{'id':'create','type':'function',
                    'function':{'name':'create_ticket','arguments':'{"employee_id":32}'}}]))
            if len(requests)==2:
                return httpx.Response(503,json={'error':{}})
            return httpx.Response(200,json=payload(None,[{'id':'summary','type':'function',
                'function':{'name':'summarize_operations','arguments':'{"answer":"Ticket 123 created"}'}}]))
        with patch('app.services.llm_provider.get_config',return_value=CONFIG), \
             patch('app.services.llm_provider.httpx.AsyncClient',side_effect=lambda **kw:original(transport=httpx.MockTransport(handle),**kw)), \
             patch('app.services.llm_provider.asyncio.sleep',new=AsyncMock()), patch('app.agent.meridian.connect_meridian',connect):
            result=await _run('Create a ticket','',operator_role='employee')
        self.assertEqual(result['status'],'answered_meridian')
        self.assertEqual(session.calls,[('create_ticket',{'employee_id':32})])
        self.assertEqual(requests[1],requests[2])
        self.assertEqual(len(requests),3)
