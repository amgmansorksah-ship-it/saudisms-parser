"""Regression tests for the local validation report using synthetic messages."""

import json
import unittest
from pathlib import Path

from tools.alinma_report import (
    FIELDS,
    FormatGroup,
    Inspection,
    ReviewSession,
    inspect_sms,
)

_EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
_SYNTHETIC_MESSAGE = (
    "Purchase: SAR 37.42; Merchant: Synthetic Demo Vendor; "
    "Date: 2026-07-23 08:19; Card: ****0000; Balance: SAR 87.65"
)


def _reviews(inspection):
    return {
        key: ("absent" if inspection.values[key] is None else "match")
        for key in FIELDS
        if key != "transaction_type"
    }


class AlinmaReportTests(unittest.TestCase):
    def setUp(self):
        self.session = ReviewSession()
        self.group = FormatGroup("English", "purchase", "A")

    def test_report_keeps_counts_but_no_message_or_parsed_values(self):
        checked = inspect_sms(_SYNTHETIC_MESSAGE)
        self.assertEqual(checked.values["merchant"], "Synthetic Demo Vendor")
        self.assertEqual(checked.values["bank"], "Alinma Bank")
        self.assertEqual(self.session.record(self.group, checked, _reviews(checked)), "matched")
        text = self.session.report()
        for secret in (
            "Synthetic Demo Vendor",
            "37.42",
            "SAR",
            "87.65",
            "2026-07-23",
            "08:19",
            "0000",
            _SYNTHETIC_MESSAGE,
        ):
            with self.subTest(value=secret):
                self.assertNotIn(secret, text)
        report = json.loads(text)
        self.assertEqual(report["cases"], 1)
        self.assertEqual(report["formats"][0]["outcomes"], {"matched": 1})

    def test_unreviewed_fields_block_recording(self):
        checked = inspect_sms(_SYNTHETIC_MESSAGE)
        with self.assertRaisesRegex(ValueError, "Review every field"):
            self.session.record(self.group, checked, {"amount": "match"})
        self.assertEqual(json.loads(self.session.report())["cases"], 0)

    def test_identifies_wrong_type_wrong_value_and_missing_field(self):
        checked = inspect_sms("شراء: ٥٫٠٠ ريال سعودي")
        reviews = _reviews(checked)
        reviews.update(amount="mismatch", merchant="missed")
        outcome = self.session.record(FormatGroup("Arabic", "refund", "B"), checked, reviews)
        self.assertEqual(outcome, "field_issues")
        issues = json.loads(self.session.report())["formats"][0]["field_issues"]
        self.assertEqual(
            issues,
            {
                "transaction_type": {"mismatch": 1},
                "amount": {"mismatch": 1},
                "merchant": {"missed": 1},
            },
        )

    def test_aggregates_rejections_and_keeps_negative_controls_separate(self):
        rejected = inspect_sms("Example of an unsupported synthetic layout")
        self.assertEqual(self.session.record(self.group, rejected, {}), "unsupported_message")
        self.session.record(self.group, rejected, {})
        negative = FormatGroup("English", "non_transaction", "A")
        self.assertEqual(self.session.record(negative, rejected, {}), "expected_rejection")
        self.assertEqual(
            self.session.record(negative, inspect_sms(_SYNTHETIC_MESSAGE), {}),
            "unexpected_acceptance",
        )
        report = json.loads(self.session.report())
        self.assertEqual(report["cases"], 4)
        self.assertEqual(
            report["formats"][0]["outcomes"],
            {
                "expected_rejection": 1,
                "unexpected_acceptance": 1,
            },
        )
        self.assertEqual(report["formats"][1]["outcomes"], {"unsupported_message": 2})
        self.assertNotIn("Example of an unsupported synthetic layout", self.session.report())

    def test_aggregates_invalid_fields_without_any_input_values(self):
        online = (_EXAMPLES / "synthetic_alinma_online_ar.txt").read_text(encoding="utf-8")
        for message, expected_field in (
            (online.replace("2024-29-02", "2025-29-02"), "transaction_date"),
            (online.replace("2024-29-02", "2024-29/02"), "transaction_date"),
            (online.replace("08:14", "08:99"), "transaction_time"),
            (online.replace("71.85", "71,85"), "amount"),
        ):
            with self.subTest(field=expected_field):
                checked = inspect_sms(message)
                self.assertEqual(checked.invalid_field, expected_field)
                self.assertEqual(self.session.record(self.group, checked, {}), "invalid_message")
        report = json.loads(self.session.report())
        self.assertEqual(report["report_version"], 3)
        self.assertEqual(report["formats"][0]["outcomes"], {"invalid_message": 4})
        self.assertEqual(
            report["formats"][0]["invalid_fields"],
            {
                "amount": 1,
                "transaction_date": 2,
                "transaction_time": 1,
            },
        )
        self.assertEqual(
            report["formats"][0]["date_failures"], {"calendar_date": 1, "date_layout": 1}
        )
        for value in ("2025-29-02", "2024-29/02", "08:99", "71,85"):
            self.assertNotIn(value, self.session.report())

    def test_report_filters_unknown_invalid_field_names(self):
        rejected = Inspection(None, "invalid_message", "Synthetic private marker")
        self.session.record(self.group, rejected, {})
        date_rejection = Inspection(None, "invalid_message", "transaction_date", "29.02.2024")
        self.session.record(self.group, date_rejection, {})
        text = self.session.report()
        report = json.loads(text)["formats"][0]
        self.assertNotIn("Synthetic private marker", text)
        self.assertNotIn("29.02.2024", text)
        self.assertEqual(report["invalid_fields"], {"message": 1, "transaction_date": 1})
        self.assertEqual(report["date_failures"], {})

    def test_does_not_accept_free_text_or_empty_messages(self):
        with self.assertRaises(ValueError):
            FormatGroup("English", "purchase", "synthetic free text")
        with self.assertRaises(ValueError):
            inspect_sms("   ")
