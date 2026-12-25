"""Offline regression checks. No paid model, network or original PDFs required."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from build import compile_draft
from dataset import ROOT, encode, read, replay, scope, validate_record, queue
from findings import finding_tag
from pipeline import independent
from reports import register_reports
from tables import arm, effect, money

EXAMPLE = ROOT / 'examples' / '1334'


class Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / '1334'
        shutil.copytree(EXAMPLE, self.folder)
        self.row = next(r for r in scope() if r['page_id'] == 1334)
        self.doc = read(self.row['path'])
        self.group = self.doc['patient_groups'][0]

    def test_example(self):
        replay()
        validate_record(self.row, self.doc)

    def test_queue(self):
        path = self.folder / 'batch.json'
        queue(scope(), '2022-B01', path)
        self.assertEqual(len(read(path)), 10)
        with self.assertRaises(ValueError):
            queue(scope(), '2022-B01', path)

    def test_dates(self):
        row = next(x for x in scope() if x['record_id'].endswith('D-828') and x['year'] == '2023')
        self.assertTrue(row['record_id'].startswith('DE-GBA-2022-'))
        self.assertEqual(row['path'].parent.name, '2023')

    def test_tags(self):
        findings = self.group['endpoint_assessments']
        self.assertEqual({finding_tag(f) for f in findings}, {
            'Favourable', 'Not usable', 'No rating impact', 'No difference', 'Negative'})
        os = [finding_tag(f) for f in findings if f['endpoint_code'] == 'OS']
        self.assertCountEqual(os, ['Favourable', 'Not usable', 'Not usable'])
        with self.assertRaises(ValueError):
            finding_tag(dict(findings[0], status='assessed', agency_direction='favourable',
                             rating_impact='not_stated'))

    def test_conflicting_tag(self):
        self.group['endpoint_assessments'][0]['tag'] = 'No difference'
        with self.assertRaisesRegex(ValueError, 'finding tag'):
            validate_record(self.row, self.doc)

    def test_paper_evidence_in_judgement(self):
        self.group['endpoint_assessments'][0]['analysis_ids'] = ['PUB_OS']
        with self.assertRaisesRegex(ValueError, 'finding links'):
            validate_record(self.row, self.doc)

    def test_economics_group(self):
        self.doc['economic_evidence'][0]['group_id'] = 'other'
        with self.assertRaisesRegex(ValueError, 'group coverage'):
            validate_record(self.row, self.doc)

    def test_row_integrity(self):
        with (self.folder / 'rows.json').open('a') as out:
            out.write(' ')
        with self.assertRaisesRegex(ValueError, 'Candidate file changed'):
            compile_draft(self.folder)

    def test_german_cells(self):
        self.assertEqual(money('2 081,60 € - 3 121,25 €'), [2081.60, 3121.25])
        self.assertEqual(effect('0,53 [0,42; 0,67] < 0,0001 + 4,5 Monate')['p_operator'], '<')
        self.assertEqual(arm(156, 'n. e. 0 (0)')['events'], 0)
        self.assertIsNone(effect('n. b. 0,009')['estimate'])

    def test_two_reports(self):
        info = dict(url='https://example.org/study', trial_id='TRIAL', basis='full_text')
        job = dict(reports=[info, dict(info, basis='abstract')])
        (self.folder / 'publication.txt').write_text('Synthetic text')
        with self.assertRaises(FileNotFoundError):
            register_reports(self.folder, job, {})
        (self.folder / 'publication2.txt').write_text('Synthetic abstract')
        reg = {}
        register_reports(self.folder, job, reg)
        self.assertEqual(reg['publication2']['extraction_basis'], 'abstract')

    def test_review_gate(self):
        # Simulate the source check here to test the separate review gate in isolation.
        checks = read(self.folder / 'checks.json')
        draft, _ = compile_draft(self.folder)
        (self.folder / 'draft.json').write_bytes(encode(draft))
        with patch('pipeline.validate', return_value=checks):
            self.assertEqual(independent(self.folder), self.doc)
            review = read(self.folder / 'review.json')
            review['verdict'] = 'needs_revision'
            (self.folder / 'review.json').write_bytes(encode(review))
            with self.assertRaisesRegex(ValueError, 'open findings'):
                independent(self.folder)
            checks['draft_sha256'] = 'changed'
            with self.assertRaisesRegex(ValueError, 'changed since review'):
                independent(self.folder)

    def test_strict_json(self):
        p = self.folder / 'bad.json'
        for example in ['{"x":1,"x":2}', '[NaN]', '[Infinity]']:
            p.write_text(example)
            with self.assertRaises(ValueError):
                read(p)


if __name__ == '__main__':
    unittest.main()
