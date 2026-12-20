"""Unit and regression tests. All message strings and example files are synthetic."""

import json
import unittest
from dataclasses import FrozenInstanceError
from datetime import date, time, timedelta
from decimal import Decimal, localcontext
from pathlib import Path

from saudisms_parser import (
    AmbiguousMessageError,
    InvalidMessageError,
    ParseError,
    TransactionType,
    UnsupportedMessageError,
    parse_sms,
)

_EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class TransactionTests(unittest.TestCase):
    def test_english_example_extracts_every_field(self):
        message = (_EXAMPLES / "synthetic_purchase_en.txt").read_text(encoding="utf-8")
        transaction = parse_sms(message)
        self.assertEqual(transaction.transaction_type, TransactionType.PURCHASE)
        self.assertEqual(transaction.amount, Decimal("45.50"))
        self.assertEqual(transaction.currency, "SAR")
        self.assertEqual(transaction.bank, "Alinma Bank")
        self.assertEqual(transaction.merchant, "Demo Cafe")
        self.assertEqual(transaction.transaction_date, date(2026, 11, 19))
        self.assertEqual(transaction.transaction_time, time(14, 5))
        self.assertEqual(transaction.remaining_balance, Decimal("1254.50"))
        self.assertEqual(transaction.balance_currency, "SAR")
        self.assertEqual(transaction.masked_card, "****0000")

    def test_arabic_example_uses_the_same_contract(self):
        message = (_EXAMPLES / "synthetic_purchase_ar.txt").read_text(encoding="utf-8")
        english = (_EXAMPLES / "synthetic_purchase_en.txt").read_text(encoding="utf-8")
        expected = parse_sms(english).to_dict()
        expected["merchant"] = "مقهى تجريبي"
        self.assertEqual(json.loads(parse_sms(message).to_json()), expected)

    def test_transaction_type_in_each_language(self):
        cases = [
            ("card purchase", "عملية شراء", TransactionType.PURCHASE),
            ("ATM withdrawal", "سحب نقدي", TransactionType.WITHDRAWAL),
            ("cash deposit", "إيداع", TransactionType.DEPOSIT),
            ("incoming transfer", "حوالة واردة", TransactionType.TRANSFER),
            ("purchase refund", "استرداد مبلغ", TransactionType.REFUND),
        ]
        for english, arabic, expected in cases:
            with self.subTest(kind=expected, language="en"):
                self.assertIs(
                    parse_sms(f"Type: {english}; Amount: SAR 20").transaction_type, expected
                )
            with self.subTest(kind=expected, language="ar"):
                self.assertIs(parse_sms(f"{arabic}: ٢٠ ر.س").transaction_type, expected)

    def test_optional_values_are_null(self):
        data = parse_sms("Purchase: SAR 45.00").to_dict()
        self.assertEqual(
            data,
            {
                "transaction_type": "purchase",
                "amount": "45.00",
                "currency": "SAR",
                "bank": None,
                "merchant": None,
                "transaction_date": None,
                "transaction_time": None,
                "remaining_balance": None,
                "balance_currency": None,
                "masked_card": None,
            },
        )

    def test_transaction_is_immutable(self):
        transaction = parse_sms("Refund: SAR 1")
        with self.assertRaises(FrozenInstanceError):
            transaction.currency = "USD"

    def test_mixed_language_and_direction_marks(self):
        message = "\ufeffشِـراء؛ المبلغ：\u200fر.س \u2067۱۲٬۳۴۵٫۰۵\u2069|لدى: مقهى الأَمَل"
        transaction = parse_sms(message)
        self.assertEqual(transaction.to_dict()["amount"], "12345.05")
        self.assertEqual(transaction.merchant, "مقهى الأَمَل")

    def test_bank_aliases_from_explicit_labels_and_senders(self):
        cases = [
            ("ALINMA", "مصرف الإنماء", "Alinma Bank"),
            ("al-rajhi", "مصرف الراجحي", "Al Rajhi Bank"),
            ("SNB", "البنك الأهلي السعودي", "Saudi National Bank"),
            ("RIYADBANK", "بنك الرياض", "Riyad Bank"),
            ("Albilad", "بنك البلاد", "Bank Albilad"),
        ]
        for sender, label, expected in cases:
            with self.subTest(bank=expected):
                self.assertEqual(parse_sms("Purchase: SAR 1", sender=sender).bank, expected)
                self.assertEqual(parse_sms(f"{label}\nPurchase: SAR 1").bank, expected)
                self.assertEqual(
                    parse_sms(f"Bank: {label}; Purchase: SAR 1", sender=sender).bank,
                    expected,
                )

    def test_does_not_guess_bank_from_merchant_or_sender_substring(self):
        transaction = parse_sms("Purchase: SAR 1; Merchant: SNB Demo", sender="AD-SNB-DEMO")
        self.assertIsNone(transaction.bank)

    def test_account_and_reference_are_omitted(self):
        message = "Deposit: SAR 10; Account: DEMO-ACCOUNT; Reference: DEMO-REFERENCE"
        blob = parse_sms(message).to_json()
        self.assertNotIn("DEMO", blob)
        self.assertNotIn("account", blob)
        self.assertNotIn("reference", blob)

    def test_card_uses_only_last_four(self):
        for value in ("0000", "*0000", "XXXX-0000", "000000 •••• 0000"):
            with self.subTest(card=value):
                self.assertEqual(
                    parse_sms(f"Purchase: SAR 1; Card: {value}").masked_card, "****0000"
                )

    def test_completed_status(self):
        for status in ("completed", "approved", "ناجحة", "تم بنجاح"):
            with self.subTest(status=status):
                self.assertEqual(
                    parse_sms(f"Purchase: SAR 1; Status: {status}").amount, Decimal("1")
                )


class MoneyTests(unittest.TestCase):
    def test_prefix_suffix_and_legacy_and_new_riyal_signs(self):
        cases = {
            "SAR 1,234.00": ("1234.00", "SAR"),
            "1.000 KWD": ("1.000", "KWD"),
            "\u20c115.1": ("15.1", "SAR"),
            "١٥٫١﷼": ("15.1", "SAR"),
            "١٥٫١ر.س.": ("15.1", "SAR"),
            "EUR 15": ("15", "EUR"),
            "15€": ("15", "EUR"),
            "US$15": ("15", "USD"),
        }
        for value, (amount, currency) in cases.items():
            with self.subTest(value=value):
                transaction = parse_sms(f"Deposit: {value}")
                self.assertEqual(transaction.to_dict()["amount"], amount)
                self.assertEqual(transaction.currency, currency)

    def test_decimal_precision_is_independent_of_context(self):
        with localcontext() as ctx:
            ctx.prec = 4
            result = parse_sms("Purchase: SAR 1,234,567,890.005")
        self.assertEqual(result.to_dict()["amount"], "1234567890.005")

    def test_foreign_transaction_and_local_balance_are_independent(self):
        result = parse_sms("Purchase: USD 10; Balance: SAR −20.20")
        self.assertEqual(result.to_dict()["remaining_balance"], "-20.20")
        self.assertEqual(result.balance_currency, "SAR")
        self.assertEqual(result.currency, "USD")

    def test_balance_without_currency_preserves_zero(self):
        result = parse_sms("Purchase: SAR 1; Balance: 0.00")
        self.assertEqual(result.to_dict()["remaining_balance"], "0.00")
        self.assertIsNone(result.balance_currency)

    def test_does_not_accept_bad_grouping_or_partial_amounts(self):
        for amount in (
            "SAR 12,34",
            "SAR ١,٢٣٤٬٥٦٧",
            "SAR 10.0001",
            "SAR 10.",
            "10",
            "10 XYZ",
            "SAR 0.00",
            "SAR -10",
            "SAR NaN",
            "SAR 1e3",
            "SAR 10 and USD 20",
            "SAR 15.50.99",
            "SAR 12 34",
            "$20",
        ):
            with self.subTest(amount=amount), self.assertRaises(InvalidMessageError):
                parse_sms(f"Deposit: {amount}")

    def test_two_currency_labels_are_ambiguous(self):
        with self.assertRaises(AmbiguousMessageError):
            parse_sms("Purchase: SAR 1 USD")


class DateTimeTests(unittest.TestCase):
    def test_explicit_offset_and_date(self):
        result = parse_sms("Transfer: SAR 2; Date: 2024-02-29T23:59:59+03:00")
        self.assertEqual(result.transaction_date, date(2024, 2, 29))
        self.assertEqual(result.transaction_time.utcoffset(), timedelta(hours=3))
        self.assertEqual(result.to_dict()["transaction_time"], "23:59:59+03:00")

    def test_unambiguous_year_last_formats(self):
        for value in ("19/12/2026", "12/19/2026", "19-12-2026", "2026/12/19"):
            with self.subTest(date=value):
                data = parse_sms(f"Refund: SAR 1; Date: {value}")
                self.assertEqual(data.transaction_date, date(2026, 12, 19))
                self.assertIsNone(data.transaction_time)

    def test_partial_date_or_time_stays_partial(self):
        result = parse_sms("Refund: SAR 1; Time: 12:00 am")
        self.assertIsNone(result.transaction_date)
        self.assertEqual(result.transaction_time, time(0, 0))
        self.assertEqual(parse_sms("Refund: SAR 1; Time: ١٢:٠٠ م").transaction_time, time(12, 0))

    def test_invalid_dates_and_times(self):
        for field in (
            "Date: 2026-02-29",
            "Date: 19/11/26",
            "Date: 11/00/2026",
            "Date: 2026-04-31",
            "Date: 2026-01-19 UTC",
            "Time: 24:00",
            "Time: 0:15pm",
            "Time: 12:99",
            "Time: 13:05+02:99",
            "Time: 13:05+24:00",
            "Time: 3:05pm+03:00",
            "Date/time: 2026-11-19",
        ):
            with self.subTest(field=field), self.assertRaises(InvalidMessageError):
                parse_sms(f"Purchase: SAR 1; {field}")

    def test_date_with_competing_interpretations(self):
        with self.assertRaises(AmbiguousMessageError):
            parse_sms("Purchase: SAR 1; Date: 01/02/2026")


class RejectionTests(unittest.TestCase):
    def test_rejects_unsupported_text_and_nonfinal_statuses(self):
        for message in (
            "Demo verification code: 000000",
            "Balance: SAR 50",
            "Interest: SAR 1",
            "Purchase: SAR 2; Status: pending",
            "Purchase: SAR 1; Status: declined",
            "Purchase: SAR 2; الحالة: مرفوضة",
            "Purchase: SAR 2; Fee: SAR 1",
            "Purchase: SAR 2 at Demo Cafe",
            "Demo notice; Purchase: SAR 1",
            "Type: debit; Amount: SAR 1",
        ):
            with self.subTest(message=message), self.assertRaises(ParseError):
                parse_sms(message)

    def test_unsupported_messages_are_distinct(self):
        with self.assertRaises(UnsupportedMessageError) as caught:
            parse_sms("Demo notice")
        self.assertEqual(caught.exception.code, "unsupported_message")

    def test_rejects_duplicate_types_fields_and_overlapping_timestamps(self):
        for message in (
            "Purchase: SAR 10; Amount: SAR 10",
            "Purchase: SAR 10; Refund",
            "Refund: SAR 5; الرصيد: 10; Balance: 10",
            "Purchase: SAR 10; Date/time: 2026-11-19 02:00; Time: 02:00",
            "Purchase: SAR 10; Date: 2026-11-19T02:00; Time: 02:00",
        ):
            with self.subTest(message=message), self.assertRaises(AmbiguousMessageError):
                parse_sms(message)

    def test_conflicting_bank_hints_are_ambiguous(self):
        with self.assertRaises(AmbiguousMessageError):
            parse_sms("Purchase: SAR 1; Bank: Alinma", sender="SNB")

    def test_malformed_oversized_and_nontext_input(self):
        for message in (
            "",
            "\t ",
            "\x00",
            "\ud800",
            "a" * 4097,
            "ﷺ" * 4096,
            "Purchase",
            "Purchase: SAR 10; Card: 0000000000000000",
            "Purchase: SAR 10; Card: ****00000",
            "Purchase: SAR 10; Merchant:",
            "Purchase: SAR 10; Merchant: 000 000 0000",
            b"Purchase: SAR 10",
        ):
            with self.subTest(message=repr(message)[:40]), self.assertRaises(InvalidMessageError):
                parse_sms(message)

    def test_unexpected_input_never_echoed_by_errors(self):
        synthetic_marker = "DEMO-PRIVATE-TEXT"
        with self.assertRaises(ParseError) as caught:
            parse_sms(f"Purchase: SAR {synthetic_marker}")
        self.assertNotIn(synthetic_marker, str(caught.exception))
