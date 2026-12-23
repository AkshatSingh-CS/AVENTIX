"""Regression tests for the Pandas data-quality warning layer."""

import unittest

import pandas as pd

from .analytics import validate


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
