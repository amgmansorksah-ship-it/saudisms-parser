"""Public types and JSON serialization."""

import json
from dataclasses import dataclass
from datetime import date, time
from decimal import Decimal
from enum import StrEnum


class TransactionType(StrEnum):
    """Transaction categories represented by the parser."""

    PURCHASE = "purchase"
    WITHDRAWAL = "withdrawal"
    DEPOSIT = "deposit"
    TRANSFER = "transfer"
    REFUND = "refund"


@dataclass(frozen=True, slots=True)
class Transaction:
    """Parsed fields. The money amounts use Decimal in Python."""

    transaction_type: TransactionType
    amount: Decimal
    currency: str
    bank: str | None = None
    merchant: str | None = None
    transaction_date: date | None = None
    transaction_time: time | None = None
    remaining_balance: Decimal | None = None
    balance_currency: str | None = None
    masked_card: str | None = None

    def to_dict(self) -> dict[str, str | None]:
        """Return JSON-compatible values, with money represented by strings."""
        return {
            "transaction_type": self.transaction_type.value,
            "amount": format(self.amount, "f"),
            "currency": self.currency,
            "bank": self.bank,
            "merchant": self.merchant,
            "transaction_date": (
                self.transaction_date.isoformat() if self.transaction_date else None
            ),
            "transaction_time": (
                self.transaction_time.isoformat() if self.transaction_time else None
            ),
            "remaining_balance": (
                format(self.remaining_balance, "f") if self.remaining_balance is not None else None
            ),
            "balance_currency": self.balance_currency,
            "masked_card": self.masked_card,
        }

    def to_json(self, *, indent: int | None = None) -> str:
        """Serialize the transaction as Unicode JSON."""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)
