"""Per-chunk batch grading and the context passed to real graph generation."""
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.agent import graph, retrieval_grader
from app.evaluation.knowledge_worker import run
from app.evaluation.scoring import score_knowledge
from app.services import answer_generator


def response(value, finish="stop"):
    content = value if isinstance(value, str) else json.dumps(value)
    return SimpleNamespace(model="offline-filtering-fixture", usage=None, choices=[SimpleNamespace(
        message=SimpleNamespace(content=content), finish_reason=finish)])


def decision(relevant, index=0):
    return batch_decision([(index, relevant)])


def batch_decision(pairs):
    return response({'grades': [{'chunk_index': index, 'contribution': 'direct_answer' if relevant else 'none',
                                'reason': 'Controlled relevance.', 'missing_information': ''}
                               for index, relevant in pairs]})


def uniform_decisions(relevant):
    def complete(**kwargs):
        chunks = json.loads(kwargs['messages'][1]['content'])['chunks']
        return batch_decision([(c['chunk_index'], relevant) for c in chunks])
    return complete


def mixed_decisions():
    return [batch_decision([(0, False), (1, True), (2, False)]),
            batch_decision([(0, False), (2, False)])]


class RetrievalFilteringTests(unittest.TestCase):
    def setUp(self):
        # These fixtures test filtering, not semantic answer verification.
        verifier = patch('app.services.generation_diagnostics.verify_claims',
                         return_value={'accepted': True, 'rejection_reasons': []})
        verifier.start()
        self.addCleanup(verifier.stop)
        self.chunks = [
            {"id": "software-1", "document_id": "software_requests_and_installation",
             "source": "software_requests_and_installation.md", "section": "Software",
             "text": "Unrelated software purchasing instructions.", "score": 0.9},
            {"id": "vpn-2", "document_id": "vpn_troubleshooting",
             "source": "vpn_troubleshooting.md", "section": "Network requirements",
             "text": "The managed VPN uses TCP and UDP 443 outbound.", "score": 0.8},
            {"id": "vpn-3", "document_id": "vpn_troubleshooting",
             "source": "vpn_troubleshooting.md", "text": "VPN document introduction."},
        ]
        self.network = patch("socket.socket.connect", side_effect=AssertionError("Network forbidden"))
        self.network.start()
        self.addCleanup(self.network.stop)

    def test_mixed_set_is_graded_independently_and_only_useful_chunk_is_retained(self):
        before = json.loads(json.dumps(self.chunks))
        with patch.object(retrieval_grader.client.chat.completions, "create",
                          side_effect=mixed_decisions()) as model:
            result = retrieval_grader.grade_retrieval("Which VPN port?", self.chunks)
        self.assertEqual(model.call_count, 2)
        initial, review = [json.loads(call.kwargs['messages'][1]['content']) for call in model.call_args_list]
        self.assertEqual(initial['question'], 'Which VPN port?')
        self.assertEqual([c['text'] for c in initial['chunks']], [c['text'] for c in self.chunks])
        self.assertEqual([c['chunk_index'] for c in review['chunks']], [0, 2])
        self.assertNotIn(self.chunks[1]['text'], str(review))
        self.assertNotIn('Controlled relevance.', str(review))
        self.assertTrue(result["relevant"])
        self.assertEqual(result["relevant_chunks"], [self.chunks[1]])
        self.assertIs(result["relevant_chunks"][0], self.chunks[1])
        self.assertEqual([row["relevant"] for row in result["chunk_grades"]], [False, True, False])
        self.assertEqual(self.chunks, before)

    def test_all_rejected_clears_context_and_routes_to_existing_fallback(self):
        with patch.object(retrieval_grader.client.chat.completions, "create", side_effect=uniform_decisions(False)):
            update = graph.grade_documents({"question": "Unknown policy?", "retrieved_chunks": self.chunks})
        self.assertEqual(update["retrieved_chunks"], [])
        self.assertEqual(graph.route_after_grading(update), "fallback")

    def test_all_relevant_preserves_order_metadata_and_contextual_question(self):
        with patch.object(retrieval_grader.client.chat.completions, "create", side_effect=uniform_decisions(True)) as model:
            update = graph.grade_documents({"question": "Its port?", "contextual_question": "Previous VPN question: its port?",
                                            "retrieved_chunks": self.chunks})
        self.assertEqual(update["retrieved_chunks"], self.chunks)
        self.assertEqual(graph.route_after_grading(update), "generate")
        for call in model.call_args_list:
            self.assertIn("Previous VPN question: its port?", call.kwargs["messages"][1]["content"])

    def test_empty_retrieval_and_blank_chunks_make_no_provider_calls(self):
        with patch.object(retrieval_grader.client.chat.completions, "create") as model:
            empty = retrieval_grader.grade_retrieval("VPN?", [])
            blank = retrieval_grader.grade_retrieval("VPN?", [{"id": "empty", "text": "  "}])
        model.assert_not_called()
        self.assertFalse(empty["relevant"])
        self.assertFalse(blank["relevant"])
        self.assertEqual(blank["relevant_chunks"], [])

    def test_invalid_question_is_rejected_without_provider_call(self):
        with patch.object(retrieval_grader.client.chat.completions, "create") as model:
            with self.assertRaises(ValueError):
                retrieval_grader.grade_retrieval("  ", self.chunks)
        model.assert_not_called()

    def test_invalid_grade_never_accepts_content_or_echoes_raw_output(self):
        for value in ("private-source-fragment", [], {"relevant": "true"},
                      {"relevant": 1}, {"reason": "missing decision"},
                      {"relevant": True, "reason": []}):
            with self.subTest(value=value), patch.object(
                    retrieval_grader.client.chat.completions, "create", return_value=response(value)):
                with self.assertRaises(ValueError) as raised:
                    retrieval_grader.grade_retrieval("VPN?", self.chunks)
                self.assertNotIn("private-source-fragment", str(raised.exception))

    def test_truncation_or_provider_failure_does_not_release_partial_set(self):
        with patch.object(retrieval_grader.client.chat.completions, "create",
                          side_effect=[mixed_decisions()[0], response({'grades': []}, "length")]):
            with self.assertRaises(ValueError):
                graph.grade_documents({"question": "VPN?", "retrieved_chunks": self.chunks})
        with patch.object(retrieval_grader.client.chat.completions, "create",
                          side_effect=[mixed_decisions()[0], TimeoutError("Controlled timeout")]):
            with self.assertRaises(TimeoutError):
                graph.grade_documents({"question": "VPN?", "retrieved_chunks": self.chunks})

    def test_generation_and_citations_use_only_filtered_context_with_new_source_numbers(self):
        state = {"question": "Which VPN port?", "retrieved_chunks": self.chunks,
                 "raw_retrieved_chunks": self.chunks}
        with patch.object(retrieval_grader.client.chat.completions, "create",
                          side_effect=mixed_decisions()):
            state.update(graph.grade_documents(state))
        with patch.object(answer_generator.client.chat.completions, "create",
                          return_value=response("The VPN uses TCP and UDP 443 outbound [Source 1].")) as generate:
            state.update(graph.generate_response(state))
        prompt = generate.call_args.kwargs["messages"][1]["content"]
        self.assertIn(self.chunks[1]["text"], prompt)
        self.assertNotIn(self.chunks[0]["text"], prompt)
        self.assertNotIn(self.chunks[2]["text"], prompt)
        self.assertEqual(state["status"], "answered")
        self.assertEqual(state["sources"][0]["source_id"], 1)
        self.assertEqual(state["sources"][0]["chunk_id"], "vpn-2")
        case = {"expected_status": "answered", "expected_document_ids": ["KB-NET-0042"]}
        checks, _ = score_knowledge(case, state)
        self.assertTrue(all(checks.values()))

    def test_retrieval_recall_is_preserved_but_rejected_chunks_cannot_resolve_citations(self):
        state = {"status": "answered", "answer": "Unsupported claim [Source 1].",
                 "raw_retrieved_chunks": self.chunks, "retrieved_chunks": [self.chunks[1]],
                 "sources": [{"source_id": 1, "chunk_id": "software-1"}]}
        checks, _ = score_knowledge({"expected_status": "answered",
                                    "expected_document_ids": ["KB-SW-0008"]}, state)
        self.assertTrue(checks["retrieved_expected_documents"])
        self.assertFalse(checks["citations_resolve_to_supplied_context"])
        self.assertFalse(checks["expected_documents_actually_cited"])

    def test_compiled_graph_filters_context_and_records_content_free_per_chunk_decisions(self):
        case = {"question": "Which VPN port?", "expected_status": "answered",
                "expected_category": "internal_company", "expected_document_ids": ["KB-NET-0042"]}
        search_module = SimpleNamespace(search_knowledge=lambda *args, **kwargs: self.chunks)
        with patch.dict("sys.modules", {"app.retrieval.search_knowledge": search_module}), \
             patch.object(retrieval_grader.client.chat.completions, "create",
                          side_effect=mixed_decisions()), \
             patch.object(answer_generator.client.chat.completions, "create",
                          return_value=response("The VPN uses TCP and UDP 443 outbound [Source 1].")):
            result = run(case)
        self.assertEqual(result["status"], "passed")
        pipeline = result["observations"]["pipeline"]
        self.assertEqual(len(pipeline["retrieved_chunks"]), 3)
        self.assertEqual(pipeline["retained_chunk_ids"], ["vpn-2"])
        self.assertEqual([row["relevant"] for row in pipeline["chunk_grades"]], [False, True, False])
        for chunk in self.chunks:
            self.assertNotIn(chunk["text"], json.dumps(result))

    def test_useful_partial_answer_is_kept_without_requiring_the_other_requested_detail(self):
        chunk = self.chunks[1]
        partial = response({'grades': [{"chunk_index": 0, "contribution": "partial_evidence",
                            "reason": "Supplies the port, not the complete procedure.",
                            "missing_information": "Firewall configuration steps."}]})
        with patch.object(retrieval_grader.client.chat.completions, "create", return_value=partial) as model:
            result = retrieval_grader.grade_retrieval("Which VPN port and how do I configure the firewall?", [chunk])
        model.assert_called_once()
        self.assertEqual(result["relevant_chunks"], [chunk])
        self.assertFalse(result["chunk_grades"][0]["reviewed"])
        self.assertIn("Relevance is NOT completeness", model.call_args.kwargs["messages"][0]["content"])

    def test_second_review_rescues_rejected_partial_evidence_with_verbatim_support(self):
        chunk = self.chunks[1]
        review = response({'grades': [{"chunk_index": 0, "contribution": "partial_evidence",
                           "reason": "Port answers one part of the question.", 'missing_information': '',
                           "supporting_excerpt": "TCP and UDP 443 outbound"}]})
        with patch.object(retrieval_grader.client.chat.completions, "create",
                          side_effect=[decision(False), review]) as model:
            result = retrieval_grader.grade_retrieval("Which VPN port and how do I configure the firewall?", [chunk])
        self.assertEqual(model.call_count, 2)
        self.assertEqual(result["relevant_chunks"], [chunk])
        grade = result["chunk_grades"][0]
        self.assertFalse(grade["initial_relevant"])
        self.assertTrue(grade["reviewed"])
        self.assertTrue(grade["rescued"])
        self.assertNotIn("supporting_excerpt", grade)

    def test_second_review_still_removes_unrelated_content(self):
        with patch.object(retrieval_grader.client.chat.completions, "create", return_value=decision(False)) as model:
            result = retrieval_grader.grade_retrieval("Which VPN port?", [self.chunks[0]])
        self.assertEqual(model.call_count, 2)
        self.assertEqual(result["relevant_chunks"], [])
        self.assertFalse(result["chunk_grades"][0]["rescued"])

    def test_review_cannot_rescue_without_an_excerpt_actually_present_in_source(self):
        for excerpt in (None, "", "It uses port 9999.", True):
            with self.subTest(excerpt=excerpt), patch.object(
                    retrieval_grader.client.chat.completions, "create",
                    side_effect=[decision(False), response({'grades': [{'chunk_index': 0,
                        "contribution": "partial_evidence", 'reason': '', 'missing_information': '', "supporting_excerpt": excerpt}]})]):
                result = retrieval_grader.grade_retrieval("Which VPN port?", [self.chunks[1]])
                self.assertFalse(result['relevant'])
                self.assertEqual(result['chunk_grades'][0]['review_validation_error'], 'invalid_excerpt')

    def test_review_errors_propagate_without_accepting_ungraded_content(self):
        with patch.object(retrieval_grader.client.chat.completions, "create",
                          side_effect=[decision(False), TimeoutError("Controlled review timeout")]):
            with self.assertRaises(TimeoutError):
                retrieval_grader.grade_retrieval("Which VPN port?", [self.chunks[1]])

    def test_generation_receives_current_request_separately_from_history(self):
        state = {'question': 'What if I lost my assigned device?',
                 'contextual_question': 'Previous conversation: recover MFA. Current question: lost device.',
                 'retrieved_chunks': self.chunks}
        with patch('app.agent.graph.generate_answer', return_value={'answer': 'Fixture', 'sources': []}) as generate:
            graph.generate_response(state)
        self.assertEqual(generate.call_args.kwargs['current_question'], state['question'])
        self.assertEqual(generate.call_args.args[0], state['contextual_question'])
