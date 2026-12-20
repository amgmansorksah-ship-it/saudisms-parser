"""Local format validation and a value-free aggregate report."""

import json
from collections import Counter
from dataclasses import dataclass, field
from importlib.metadata import version

from saudisms_parser import InvalidMessageError, ParseError, TransactionType, parse_sms

LANGUAGES = ("Arabic", "English", "Mixed")
TRANSACTION_TYPES = (*[kind.value for kind in TransactionType], "non_transaction")
FORMAT_GROUPS = tuple("ABCDEFGH")
FIELDS = {
    "transaction_type": "Transaction type",
    "amount": "Amount",
    "currency": "Currency",
    "bank": "Bank (sender hint)",
    "merchant": "Merchant",
    "transaction_date": "Date",
    "transaction_time": "Time",
    "remaining_balance": "Remaining balance",
    "balance_currency": "Balance currency",
    "masked_card": "Masked card",
}
_ERROR_CODES = frozenset({"invalid_message", "unsupported_message", "ambiguous_message"})
_INVALID_FIELDS = frozenset({*FIELDS, "date_time"})
_DATE_FAILURES = frozenset({"date_layout", "calendar_date"})


@dataclass(frozen=True, order=True)
class FormatGroup:
    """Three learner-assigned labels from fixed menus."""

    language: str
    transaction_type: str
    group: str

    def __post_init__(self) -> None:
        if (
            self.language not in LANGUAGES
            or self.transaction_type not in TRANSACTION_TYPES
            or self.group not in FORMAT_GROUPS
        ):
            raise ValueError("Choose a language, expected type, and format group.")


@dataclass(frozen=True, repr=False)
class Inspection:
    """Private values for on-screen comparison, or a fixed failure code."""

    values: dict[str, str | None] | None
    error: str | None = None
    invalid_field: str | None = None
    date_failure: str | None = None


def inspect_sms(message: str) -> Inspection:
    """Use the Alinma layout rules after the reviewer checks the inbox sender."""
    if not message.strip():
        raise ValueError("Enter one message to review.")
    try:
        return Inspection(parse_sms(message, sender="Alinma").to_dict())
    except InvalidMessageError as error:
        reason = error.reason if error.field == "transaction_date" else None
        return Inspection(None, error.code, _safe_invalid_field(error.field), reason)
    except ParseError as error:
        code = error.code if error.code in _ERROR_CODES else "parse_error"
        return Inspection(None, code)


def _safe_invalid_field(field_name: str | None) -> str:
    return field_name if field_name and field_name in _INVALID_FIELDS else "message"


@dataclass
class _Counts:
    outcomes: Counter[str] = field(default_factory=Counter)
    field_issues: dict[str, Counter[str]] = field(default_factory=dict)
    invalid_fields: Counter[str] = field(default_factory=Counter)
    date_failures: Counter[str] = field(default_factory=Counter)


class ReviewSession:
    """Aggregate only fixed metadata, outcomes, and field names."""

    def __init__(self) -> None:
        self._groups: dict[FormatGroup, _Counts] = {}
        self.count = 0

    def record(self, group: FormatGroup, inspection: Inspection, reviews: dict[str, str]) -> str:
        """Record a manually reviewed case or a parser rejection."""
        values = inspection.values
        issues: dict[str, str] = {}
        if group.transaction_type == "non_transaction":
            outcome = "expected_rejection" if values is None else "unexpected_acceptance"
        elif values is None:
            outcome = inspection.error if inspection.error in _ERROR_CODES else "parse_error"
        else:
            if values["transaction_type"] != group.transaction_type:
                issues["transaction_type"] = "mismatch"
            for key in FIELDS:
                if key == "transaction_type":
                    continue
                allowed = ("absent", "missed") if values[key] is None else ("match", "mismatch")
                verdict = reviews.get(key)
                if verdict not in allowed:
                    raise ValueError("Review every field before recording this case.")
                if verdict in ("missed", "mismatch"):
                    issues[key] = verdict
            outcome = "field_issues" if issues else "matched"

        counts = self._groups.setdefault(group, _Counts())
        counts.outcomes[outcome] += 1
        if outcome == "invalid_message":
            invalid_field = _safe_invalid_field(inspection.invalid_field)
            counts.invalid_fields[invalid_field] += 1
            date_failure = inspection.date_failure
            if invalid_field == "transaction_date" and date_failure in _DATE_FAILURES:
                counts.date_failures[date_failure] += 1
        for key, issue in issues.items():
            counts.field_issues.setdefault(key, Counter())[issue] += 1
        self.count += 1
        return outcome

    def report(self) -> str:
        """Serialize metadata and counts without accessing the original cases."""
        return json.dumps(
            {
                "report_version": 3,
                "bank_under_review": "Alinma Bank",
                "sender_hint": "Alinma",
                "parser_version": version("saudisms-parser"),
                "cases": self.count,
                "formats": [
                    {
                        "language": group.language,
                        "expected_type": group.transaction_type,
                        "format_group": group.group,
                        "outcomes": dict(counts.outcomes),
                        "invalid_fields": dict(counts.invalid_fields),
                        "date_failures": dict(counts.date_failures),
                        "field_issues": {
                            key: dict(counter) for key, counter in counts.field_issues.items()
                        },
                    }
                    for group, counts in sorted(self._groups.items())
                ],
            },
            indent=2,
            sort_keys=True,
        )
