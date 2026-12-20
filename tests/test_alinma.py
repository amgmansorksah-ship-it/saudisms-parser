"""Tests for two Alinma layouts using independently invented values."""

import unittest
from datetime import date, time
from decimal import Decimal
from pathlib import Path

from saudisms_parser import (
    AmbiguousMessageError,
    InvalidMessageError,
    TransactionType,
    UnsupportedMessageError,
    parse_sms,
)

_EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
_ONLINE = (_EXAMPLES / "synthetic_alinma_online_ar.txt").read_text(encoding="utf-8")
_POS = (_EXAMPLES / "synthetic_alinma_pos_ar.txt").read_text(encoding="utf-8")


class AlinmaFormatTests(unittest.TestCase):
    def test_online_purchase_preserves_fields_and_discards_the_account(self):
        transaction = parse_sms(_ONLINE, sender="مصرف الإنماء")
        self.assertIs(transaction.transaction_type, TransactionType.PURCHASE)
        self.assertEqual(transaction.amount, Decimal("71.85"))
        self.assertEqual(transaction.currency, "SAR")
        self.assertEqual(transaction.bank, "Alinma Bank")
        self.assertEqual(transaction.merchant, "متجر تجريبي")
        self.assertEqual(transaction.transaction_date, date(2024, 2, 29))
        self.assertEqual(transaction.transaction_time, time(8, 14))
        self.assertIsNone(transaction.transaction_time.tzinfo)
        self.assertEqual(transaction.masked_card, "****0000")
        self.assertIsNone(transaction.remaining_balance)
        self.assertNotIn("9999", transaction.to_json())

    def test_online_purchase_accepts_year_last_slashes_and_typographic_dashes(self):
        for day in (
            "29-02-2024",
            "02-29-2024",
            "2024/29/02",
            "29/02/2024",
            "2024\u201129\u201102",
            "2024\u201329\u201302",
            "٢٩\u2212٠٢\u2212٢٠٢٤",
        ):
            with self.subTest(day=day):
                message = _ONLINE.replace("2024-29-02", day)
                transaction = parse_sms(message, sender="Alinma")
                self.assertEqual(transaction.transaction_date, date(2024, 2, 29))
                self.assertEqual(transaction.transaction_time, time(8, 14))

    def test_online_date_failures_distinguish_layout_from_calendar(self):
        for day, reason in (
            ("2024-29/02", "date_layout"),
            ("29.02.2024", "date_layout"),
            ("2025/29/02", "calendar_date"),
        ):
            with self.subTest(day=day):
                with self.assertRaises(InvalidMessageError) as caught:
                    parse_sms(_ONLINE.replace("2024-29-02", day), sender="Alinma")
                self.assertEqual(caught.exception.field, "transaction_date")
                self.assertEqual(caught.exception.reason, reason)

    def test_pos_purchase_preserves_case_and_order_independent_timestamp(self):
        for timestamp in (
            "10:07 07-24-2025",
            "24-07-2025 10:07",
            "07-24-2025 10:07",
            "10:07 24-07-2025",
        ):
            with self.subTest(timestamp=timestamp):
                message = _POS.replace("10:07 07-24-2025", timestamp)
                transaction = parse_sms(message, sender="Alinma")
                self.assertEqual(
                    transaction.to_dict(),
                    {
                        "transaction_type": "purchase",
                        "amount": "63.70",
                        "currency": "SAR",
                        "bank": "Alinma Bank",
                        "merchant": "Synthetic Market",
                        "transaction_date": "2025-07-24",
                        "transaction_time": "10:07:00",
                        "remaining_balance": None,
                        "balance_currency": None,
                        "masked_card": "****0000",
                    },
                )

    def test_online_date_variants_do_not_expand_the_pos_layout(self):
        for day in ("2025-24-07", "07/24/2025", "07\u201124\u20112025"):
            with self.subTest(day=day):
                online = _ONLINE.replace("2024-29-02", day)
                self.assertEqual(
                    parse_sms(online, sender="Alinma").transaction_date, date(2025, 7, 24)
                )
                pos = _POS.replace("07-24-2025", day)
                with self.assertRaises(InvalidMessageError) as caught:
                    parse_sms(pos, sender="Alinma")
                self.assertEqual(caught.exception.reason, "date_layout")

    def test_only_sar_is_supported_for_the_alinma_layouts(self):
        for message in (_ONLINE, _POS):
            for currency in ("USD", "KWD"):
                with self.subTest(currency=currency), self.assertRaises(UnsupportedMessageError):
                    parse_sms(message.replace("SAR", currency), sender="Alinma")
        self.assertEqual(parse_sms("Purchase: USD 7", sender="Alinma").currency, "USD")

    def test_normalizes_arabic_digits_spacing_and_mask_direction(self):
        message = (
            _ONLINE.replace("SAR 71.85", "٧١٫٨٥ SAR")
            .replace("*0000 مدى-ApplePay", "Apple Pay-مدى ٠٠٠٠*")
            .replace("2024-29-02 08:14", "٠٨:١٤ ٢٠٢٤-٢٩-٠٢")
            .replace("\n", "\r\n")
        )
        transaction = parse_sms(message, sender="ALINMA")
        self.assertEqual(transaction.amount, Decimal("71.85"))
        self.assertEqual(transaction.masked_card, "****0000")
        self.assertEqual(transaction.transaction_date, date(2024, 2, 29))

    def test_requires_alinma_sender_hint_and_preserves_generic_parsing(self):
        for message in (_ONLINE, _POS):
            for sender in (None, "SNB"):
                with self.subTest(sender=sender), self.assertRaises(UnsupportedMessageError):
                    parse_sms(message, sender=sender)
        simple = parse_sms("Purchase: SAR 7", sender="Alinma")
        self.assertEqual(simple.amount, Decimal(7))
        self.assertEqual(simple.bank, "Alinma Bank")

    def test_requires_unambiguous_month_and_day(self):
        for message in (
            _ONLINE.replace("2024-29-02", "2024-03-02"),
            _ONLINE.replace("2024-29-02", "03/02/2024"),
            _POS.replace("07-24-2025", "07-08-2025"),
        ):
            with self.assertRaises(AmbiguousMessageError):
                parse_sms(message, sender="Alinma")

    def test_rejects_invalid_times_dates_and_amounts(self):
        for message in (
            _ONLINE.replace("2024-29-02", "2025-29-02"),
            _ONLINE.replace("08:14", "24:01"),
            _POS.replace("07-24-2025", "14-44-2025"),
            _POS.replace("SAR 63.70", "SAR 6,70"),
        ):
            with self.assertRaises(InvalidMessageError):
                parse_sms(message, sender="Alinma")

    def test_rejects_extra_lines_missing_channels_and_unmasked_identifiers(self):
        for message in (
            _ONLINE + "تنبيه تجريبي\n",
            _ONLINE.replace("*9999", "0000000000000000"),
            _POS.replace("*0000", "0000000000000000"),
            _POS.replace(" ابل-باي", ""),
            _POS.replace("شراء ", "رفض شراء ", 1),
            _POS + _POS,
        ):
            with self.assertRaises(UnsupportedMessageError):
                parse_sms(message, sender="Alinma")
