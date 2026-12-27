"""Regression tests for insight reference distributions."""

import unittest

import pandas as pd

from .analytics import add_insights


def event(attendance, rating, score, *, valid=True, event_type="Workshop"):
    return {
        "event_type": event_type,
        "attendance": attendance,
        "feedback_rating": rating,
        "score": score,
        "is_valid": valid,
        "conversion_rate": 50.0,
        "completion_rate": 70.0,
        "feedback_tier": "High Confidence",
    }


class InsightReferenceTests(unittest.TestCase):
    def test_invalid_events_do_not_change_valid_insights(self):
        rows = [
            event(10, 5, 20),
            event(30, 3, 40),
            event(40, 2, 60),
        ]
        expected = add_insights(pd.DataFrame(rows))["headline_insight"].tolist()
        self.assertEqual(expected[0], "High Quality / Low Reach")
        rows.append(event(10000, 100, 100, valid=False))
        actual = add_insights(pd.DataFrame(rows))["headline_insight"].tolist()
        self.assertEqual(actual[:-1], expected)
        self.assertEqual(actual[-1], "Data Quality Issue")

    def test_invalid_rows_do_not_count_toward_type_sample_size(self):
        rows = [
            event(10, 5, 20),
            event(30, 3, 40),
            event(40, 2, 60),
            event(100, 5, 100, event_type="Seminar"),
            event(100, 5, 100, event_type="Seminar"),
        ]
        expected = add_insights(pd.DataFrame(rows))["headline_insight"].tolist()
        rows.append(event(10000, 100, 100, valid=False))
        actual = add_insights(pd.DataFrame(rows))["headline_insight"].tolist()
        self.assertEqual(actual[:-1], expected)
        self.assertEqual(actual[-1], "Data Quality Issue")

    def test_all_invalid_events_remain_data_quality_warnings(self):
        result = add_insights(pd.DataFrame([
            event(10, 5, 20, valid=False),
            event(20, 3, 40, valid=False),
        ]))
        self.assertEqual(result["headline_insight"].tolist(), ["Data Quality Issue"] * 2)
