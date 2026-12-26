"""Regression tests for the Pandas data-quality warning layer."""

import unittest

import pandas as pd

from .analytics import add_insights, validate


class DataQualityValidationTests(unittest.TestCase):
    @staticmethod
    def row(**changes):
        row = {
            'registrations': 10,
            'attendance': 8,
            'completion': 7,
            'feedback_responses': 5,
            'feedback_rating': 4.0,
        }
        row.update(changes)
        return row

    def test_numeric_rules_flag_invalid_records_without_dropping_them(self):
        cases = [
            ({'registrations': -1}, 'Negative registrations'),
            ({'attendance': -1}, 'Negative attendance'),
            ({'completion': -1}, 'Negative completion'),
            ({'feedback_responses': -1}, 'Negative feedback responses'),
            ({'feedback_rating': 0.9}, 'Feedback rating outside 1–5'),
            ({'feedback_rating': 5.1}, 'Feedback rating outside 1–5'),
            ({'feedback_rating': float('inf')}, 'Feedback rating outside 1–5'),
        ]
        for changes, reason in cases:
            with self.subTest(changes=changes):
                result = validate(pd.DataFrame([self.row(**changes)]))
                self.assertEqual(len(result), 1)
                self.assertFalse(result.iloc[0]['is_valid'])
                self.assertIn(reason, result.iloc[0]['data_issue'])

    def test_multiple_reasons_are_preserved(self):
        row = self.row(registrations=2, attendance=3, completion=4, feedback_rating=6)
        result = validate(pd.DataFrame([row])).iloc[0]
        self.assertFalse(result['is_valid'])
        self.assertEqual(
            result['data_issue'],
            'Attendance > Registrations & Completion > Attendance & Feedback rating outside 1–5',
        )

    def test_optional_values_and_boundary_ratings_are_valid(self):
        result = validate(pd.DataFrame([
            self.row(completion=None, feedback_rating=None, feedback_responses=0),
            self.row(feedback_rating=1),
            self.row(feedback_rating=5),
            self.row(registrations=0, attendance=0, completion=0),
        ]))
        self.assertTrue(result['is_valid'].all())
        self.assertEqual(result['data_issue'].tolist(), ['', '', '', ''])

    def test_empty_input_still_has_validation_columns(self):
        result = validate(pd.DataFrame())
        self.assertTrue(result.empty)
        self.assertIn('is_valid', result.columns)
        self.assertIn('data_issue', result.columns)


class InsightReferenceTests(unittest.TestCase):
    def test_invalid_records_do_not_distort_valid_event_benchmarks(self):
        records = [
            {'event_type': 'Workshop', 'is_valid': True, 'score': None,
             'feedback_rating': rating, 'attendance': attendance,
             'conversion_rate': 80.0, 'completion_rate': 80.0,
             'feedback_tier': 'High Confidence'}
            for rating, attendance in [(4, 10), (3, 15), (2, 20), (1, 30)]
        ]
        baseline = add_insights(pd.DataFrame(records))
        self.assertEqual(baseline.loc[0, 'headline_insight'], 'High Quality / Low Reach')
        invalid = [dict(records[0], is_valid=False, feedback_rating=100, attendance=1000)] * 2
        combined = add_insights(pd.DataFrame(records + invalid))
        self.assertEqual(combined.loc[:3, 'headline_insight'].tolist(),
                         baseline['headline_insight'].tolist())
        self.assertEqual(combined.loc[4:, 'headline_insight'].tolist(),
                         ['Data Quality Issue', 'Data Quality Issue'])

    def test_all_invalid_records_still_receive_an_insight(self):
        records = pd.DataFrame([{
            'event_type': 'Workshop', 'is_valid': False, 'score': None,
            'feedback_rating': 99, 'attendance': 1000,
            'conversion_rate': 1000.0, 'completion_rate': 100.0,
            'feedback_tier': 'High Confidence',
        }])
        result = add_insights(records)
        self.assertEqual(result.loc[0, 'headline_insight'], 'Data Quality Issue')
