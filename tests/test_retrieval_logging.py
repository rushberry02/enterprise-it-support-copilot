"""Retrieval must not crash or disclose conversation text through console logs."""
from contextlib import redirect_stdout
import importlib.util
import io
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


class RetrievalLoggingTests(unittest.TestCase):
    def test_non_ascii_history_works_with_windows_cp1252_stdout(self):
        question = 'Previous answer: single\u2011use code. User: recover MFA \u092e\u0926\u0926'
        self.check_query(question)

    def test_ascii_private_history_is_not_logged_either(self):
        self.check_query('Private conversation: employee@example.invalid asks about MFA')

    def check_query(self, question):
        index = Mock()
        index.search.return_value = SimpleNamespace(
            usage=SimpleNamespace(embed_total_tokens=10),
            result=SimpleNamespace(hits=[SimpleNamespace(id='mfa-1', score=0.9,
                                                       fields={'text': 'Recovery procedure.', 'document_id': 'mfa_enrollment_and_recovery'})]))
        pc = SimpleNamespace(Index=Mock(return_value=index))
        path = Path(__file__).resolve().parents[1] / 'app/retrieval/search_knowledge.py'
        spec = importlib.util.spec_from_file_location('retrieval_logging_fixture', path)
        module = importlib.util.module_from_spec(spec)
        with patch.dict('sys.modules', {'pinecone': SimpleNamespace(Pinecone=Mock(return_value=pc))}), \
             patch('dotenv.load_dotenv'), patch.dict('os.environ', {'PINECONE_API_KEY': 'offline-fixture'}):
            spec.loader.exec_module(module)
        buffer = io.BytesIO()
        output = io.TextIOWrapper(buffer, encoding='cp1252', errors='strict')
        with redirect_stdout(output), patch('socket.socket.connect', side_effect=AssertionError('Network forbidden')):
            result = module.search_knowledge(question, top_k=5)
        output.flush()
        logged = buffer.getvalue().decode('cp1252')
        self.assertNotIn(question, logged)
        self.assertNotIn('employee@example.invalid', logged)
        self.assertEqual(index.search.call_args.kwargs['inputs'], {'text': question})
        self.assertEqual(result[0]['id'], 'mfa-1')
        self.assertIn('Unique chunks retrieved: 1', logged)
