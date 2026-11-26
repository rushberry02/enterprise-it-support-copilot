"""Batch boundaries, index matching, evidence isolation and bounded request count."""
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from app.agent import retrieval_grader as grader


def row(index, relevant, **extra):
    return {'chunk_index': index, 'contribution': ('direct_answer' if relevant else 'none') if type(relevant) is bool else relevant, 'reason': 'Fixture decision.',
            'missing_information': '', **extra}


def response(rows, finish='stop'):
    return SimpleNamespace(choices=[SimpleNamespace(finish_reason=finish,
        message=SimpleNamespace(content=json.dumps({'grades': rows})))])


class RetrievalBatchTests(unittest.TestCase):
    def setUp(self):
        tripwire = patch('socket.socket.connect', side_effect=AssertionError('Network forbidden'))
        tripwire.start()
        self.addCleanup(tripwire.stop)
        self.chunks = [{'id': f'chunk-{i}', 'text': f'Unique source evidence number {i}.',
                        'source': 'fixture.md', 'score': 1 - i / 100} for i in range(15)]

    def test_fifteen_negative_chunks_need_three_initial_and_three_review_calls(self):
        requests = []
        def complete(**kwargs):
            body = json.loads(kwargs['messages'][1]['content'])
            requests.append(body)
            return response([row(c['chunk_index'], False) for c in body['chunks']])
        with patch.object(grader.client.chat.completions, 'create', side_effect=complete) as model:
            result = grader.grade_retrieval('A question', self.chunks)
        self.assertEqual(model.call_count, 6)
        self.assertEqual([len(b['chunks']) for b in requests], [5] * 6)
        self.assertEqual(result['grading_diagnostics'], {'batch_size': 5, 'initial_requests': 3, 'review_requests': 3})
        self.assertFalse(result['relevant'])
        self.assertTrue(all(g['reviewed'] for g in result['chunk_grades']))

    def test_all_positive_requires_only_three_calls(self):
        def complete(**kwargs):
            return response([row(c['chunk_index'], True) for c in json.loads(kwargs['messages'][1]['content'])['chunks']])
        with patch.object(grader.client.chat.completions, 'create', side_effect=complete) as model:
            result = grader.grade_retrieval('A question', self.chunks)
        self.assertEqual(model.call_count, 3)
        self.assertEqual(result['relevant_chunks'], self.chunks)
        self.assertEqual(result['grading_diagnostics']['review_requests'], 0)

    def test_sparse_reviews_are_rebatched_and_shuffled_results_keep_original_order(self):
        requests = []
        chunks = self.chunks[:12]
        def complete(**kwargs):
            body = json.loads(kwargs['messages'][1]['content'])
            reviewing = 'fresh second review' in kwargs['messages'][0]['content']
            requests.append((reviewing, body['chunks']))
            rows = []
            for c in reversed(body['chunks']):
                i = c['chunk_index']
                if reviewing:
                    rows.append(row(i, i in (1, 11), **({'supporting_excerpt': c['text']} if i in (1, 11) else {})))
                else:
                    rows.append(row(i, i % 2 == 0))
            return response(rows)
        with patch.object(grader.client.chat.completions, 'create', side_effect=complete) as model:
            result = grader.grade_retrieval('A question', chunks)
        self.assertEqual(model.call_count, 5)
        self.assertEqual([len(items) for review, items in requests], [5, 5, 2, 5, 1])
        self.assertEqual([c['chunk_index'] for review, items in requests if review for c in items], [1, 3, 5, 7, 9, 11])
        self.assertEqual(result['relevant_chunks'], [chunks[i] for i in (0, 1, 2, 4, 6, 8, 10, 11)])
        self.assertTrue(result['chunk_grades'][11]['rescued'])
        self.assertIs(result['relevant_chunks'][-1], chunks[11])
        self.assertNotIn('supporting_excerpt', json.dumps(result))
        self.assertNotIn('Unique source evidence', json.dumps(result['chunk_grades']))

    def test_blank_chunks_do_not_consume_calls_or_shift_indices(self):
        chunks = [{'text': ''}, self.chunks[1], {'text': '  '}, self.chunks[3]]
        with patch.object(grader.client.chat.completions, 'create', return_value=response([row(3, True), row(1, True)])) as model:
            result = grader.grade_retrieval('A question', chunks)
        model.assert_called_once()
        body = json.loads(model.call_args.kwargs['messages'][1]['content'])
        self.assertEqual([c['chunk_index'] for c in body['chunks']], [1, 3])
        self.assertEqual([g['relevant'] for g in result['chunk_grades']], [False, True, False, True])
        self.assertFalse(result['chunk_grades'][0]['reviewed'])

    def test_missing_duplicate_unknown_or_wrongly_typed_indices_fail_closed(self):
        for rows in ([row(0, True)], [row(0, True), row(0, False)],
                     [row(0, True), row(99, True)], [row(True, True), row(0, True)],
                     [row('1', True), row(0, True)], [row(0, 'true'), row(1, True)],
                     [row(0, True, reason=[]), row(1, True)]):
            with self.subTest(rows=rows), patch.object(grader.client.chat.completions, 'create', return_value=response(rows)):
                with self.assertRaises(ValueError):
                    grader.grade_retrieval('A question', self.chunks[:2])

    def test_review_cannot_borrow_an_excerpt_from_a_different_chunk(self):
        initial = response([row(0, False), row(1, False)])
        review = response([row(0, True, supporting_excerpt=self.chunks[1]['text']), row(1, False)])
        with patch.object(grader.client.chat.completions, 'create', side_effect=[initial, review]):
            result = grader.grade_retrieval('A question', self.chunks[:2])
        self.assertFalse(result['relevant'])
        self.assertEqual(result['chunk_grades'][0]['review_validation_error'], 'invalid_excerpt')

    def test_invalid_rescue_does_not_discard_other_initially_accepted_evidence(self):
        initial=response([row(0,True),row(1,False)])
        review=response([row(1,True,supporting_excerpt='Invented supporting text')])
        with patch.object(grader.client.chat.completions,'create',side_effect=[initial,review]):
            result=grader.grade_retrieval('A question',self.chunks[:2])
        self.assertEqual(result['relevant_chunks'],[self.chunks[0]])
        self.assertFalse(result['chunk_grades'][1]['rescued'])

    def test_later_batch_failure_does_not_release_earlier_accepted_chunks(self):
        first = response([row(i, True) for i in range(5)])
        for failure in (TimeoutError('private-detail'), response([row(5, True)], finish='length')):
            with self.subTest(failure=type(failure).__name__), patch.object(
                    grader.client.chat.completions, 'create', side_effect=[first, failure]):
                with self.assertRaises((ValueError, TimeoutError)):
                    grader.grade_retrieval('A question', self.chunks[:6])
