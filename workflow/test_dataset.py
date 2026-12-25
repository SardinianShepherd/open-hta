"""Regression cases for judgement, study, citation and cost relationships."""
import unittest

from dataset import read, scope, validate_record
from findings import finding_tag


class DatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {r['procedure_id'].split('-')[-1]: r for r in scope()}

    def case(self, number):
        self.row = self.rows[str(number)]
        self.doc = read(self.row['path'])
        validate_record(self.row, self.doc)
        self.group = self.doc['patient_groups'][0]
        self.costs = self.doc['economic_evidence']

    def finding(self, endpoint):
        return next(f for f in self.group['endpoint_assessments'] if f['endpoint_code'] == endpoint)

    def reject(self, message):
        with self.assertRaisesRegex(ValueError, message):
            validate_record(self.row, self.doc)

    def test_judgement_combinations(self):
        cases = [
            ('assessed', 'unfavourable', 'reduces', 'Negative'),
            ('assessed', 'no_difference', 'reduces', 'No difference'),
            ('assessed', 'no_difference', 'supports', 'No difference'),
            ('unavailable', 'not_stated', 'reduces', 'Not usable'),
            ('unusable', 'not_stated', 'reduces', 'Not usable'),
            ('unusable', 'favourable', 'no_impact', 'Not usable'),
            ('supplementary', 'unfavourable', 'no_impact', 'No rating impact'),
        ]
        for impact in ('no_impact', 'not_stated'):
            for direction in ('unfavourable', 'no_difference'):
                cases.append(('unusable', direction, impact, 'Not usable'))
            for direction in ('favourable', 'no_difference'):
                cases.append(('supplementary', direction, impact, 'No rating impact'))
        for status, direction, impact, expected in cases:
            with self.subTest(status=status, direction=direction, impact=impact):
                f = dict(status=status, agency_direction=direction, rating_impact=impact, endpoint_code='OS')
                self.assertEqual(finding_tag(f), expected)

    def test_contradictory_judgements(self):
        for status, direction, impact in [('supplementary', 'favourable', 'supports'),
                                          ('unusable', 'unfavourable', 'detracts'),
                                          ('assessed', 'favourable', 'reduces'),
                                          ('assessed', 'unfavourable', 'supports')]:
            with self.assertRaises(ValueError):
                finding_tag(dict(status=status, agency_direction=direction, rating_impact=impact,
                                 endpoint_code='OS'))

    def test_mixed_study_links_require_exact_owner_path_and_endpoint(self):
        for field, value in [('analysis_path', '/additional_evidence/0/endpoints/0/analyses/0'),
                             ('evidence_id', 'EXT-190-201/202'), ('analysis_id', 'GBA_OS_201')]:
            self.case(849)
            self.finding('OS')['analysis_links'][1][field] = value
            self.reject('finding links')
        self.case(849)
        del self.finding('OS')['analysis_links']
        self.reject('finding links')
        self.case(849)
        self.finding('OS')['endpoint_code'] = 'TIME_TO_PROGRESSION'
        self.reject('finding links')

    def test_pooled_analysis_requires_contributors(self):
        self.case(535)
        aggregate = next(e for e in self.doc['additional_evidence'] if e['evidence_id'] == 'MA-01')
        aggregate['contributing_studies'].clear()
        self.reject('finding contributors')
        self.case(491)
        self.doc['additional_evidence'][0]['contributing_studies'][0]['trial_id'] = 'unrelated'
        self.reject('finding contributors')

    def test_context_cannot_replace_direct_evidence(self):
        self.case(849)
        for citation in self.finding('OS')['references']:
            citation['role'] = 'context_only'
        self.reject('finding sources')
        self.case(849)
        self.finding('OS')['analysis_ids'] = []
        self.finding('OS')['analysis_links'] = []
        self.reject('finding links')
        self.case(849)
        self.doc['additional_evidence'][0]['endpoints'][0]['analyses'][0]['source_url'] = 'https://example.org'
        self.reject('analysis URL')

    def test_papers_are_context_only(self):
        for case, code in [(631, 'PCR'), (735, 'SVR12')]:
            self.case(case)
            f = self.finding(code)
            paper = f['publication_links'][0]
            self.assertNotIn(paper['analysis_id'], f['analysis_ids'])
            paper['source'] = 'decision'
            self.reject('publication link')
            self.case(case)
            f = self.finding(code)
            f['analysis_ids'].append(f['publication_links'][0]['analysis_id'])
            f['analysis_links'].extend(f['publication_links'])
            self.reject('finding links')

    def test_single_document_needs_analysis_and_matching_source(self):
        for case, code in [(479, 'FEV1_PCT'), (481, 'FEV1_PCT'), (500, 'CFQR_NON_G551D'),
                           (610, 'EORTC_QLQ_C30_SYMPTOMS'), (658, 'HRQOL')]:
            self.case(case)
            self.finding(code)['references'][0]['pdf_pages'] = [1]
            self.reject('finding sources')
            self.case(case)
            del self.finding(code)['source_coverage']
            self.reject('finding sources')
        self.case(658)
        self.finding('HRQOL')['source_coverage'] = 'transfer_in_reasons_only'
        self.reject('finding sources')

    def test_unmatched_cost_is_never_assigned_to_a_missing_comparator(self):
        self.case(518)
        self.group['agency_comparators'][2]['cost_paths'] = ['/economic_evidence/0/comparator_cost/options/2']
        self.reject('unmatched cost')
        self.case(518)
        self.costs[0]['comparator_cost']['options'][2]['unmatched_comparator_issue_id'] = 'missing'
        self.reject('unmatched cost')

    def test_mirrored_costs_must_agree_and_have_full_coverage(self):
        self.case(652)
        self.costs[1]['comparator_cost']['options'][0]['low'] += 1
        self.reject('shared cost table')
        self.case(652)
        self.doc['patient_groups'][1]['agency_comparators'][0]['cost_paths'].pop()
        self.reject('comparator costs')
        self.case(652)
        for i, n in enumerate((1, 0)):
            comp = self.doc['patient_groups'][i]['agency_comparators'][0]
            comp['cost_paths'][0] = f'/economic_evidence/{i}/comparator_cost/options/{n}'
        self.reject('comparator costs')
        self.case(652)
        self.group['agency_comparators'][0]['cost_paths'][0] = '/economic_evidence/1/comparator_cost/options/0'
        self.reject('comparator costs')

    def test_both_cost_periods_required(self):
        self.case(808)
        self.costs[1]['unit'] = self.costs[0]['unit']
        self.reject('cost periods')
        self.case(808)
        self.group['agency_comparators'][0]['cost_paths'].pop()
        self.reject('comparator costs')
        self.case(808)
        a, b = [c['cost_paths'] for c in self.group['agency_comparators']]
        a[1], b[1] = b[1], a[1]
        self.reject('comparator costs by period')

    def test_amendment_requires_matching_resolution_and_source(self):
        self.case(726)
        self.doc['assessment']['amendments'][0]['date'] = '2022-05-06'
        self.reject('scope')
        self.case(726)
        self.doc['sources']['amendment']['url'] = self.doc['sources']['decision']['url']
        self.reject('scope')
        self.case(726)
        self.doc['assessment']['decision_url'] = self.row['decision_url']
        self.reject('scope')
